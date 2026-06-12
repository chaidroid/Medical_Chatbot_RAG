# 01-01 — Intraday OHLCV (Dhan vendor + gateway)

Read `AGENTS.md` before starting.

Related: **[01 — Dhan market feed adapter](01-dhan-market-feed-adapter.md)** (WebSocket live feed). **01-01** is **REST intraday minute OHLCV** via Dhan `POST /v2/charts/intraday` and a stable gateway route. Sibling: **[01-02 — Intraday OHLCV range](01-02-intraday-ohlcv-range.md)** (`from` / `to` query window on a separate path).

---

## Gateway (client-facing)

| Method | Path | Role |
| ------ | ---- | ---- |
| `GET` | `/api/v1/{trading_symbol}/ohlcv/{interval}` | Minute OHLCV for the instrument identified by `{trading_symbol}` |

### Path parameters

| Param | Definition |
| ----- | ---------- |
| `{trading_symbol}` | **Full Fyers `trading_symbol` (CSV column 9)** as used in [`02-instrument-contracts-snapshot.md`](02-instrument-contracts-snapshot.md), **URL path–encoded** (e.g. `NSE%3ANIFTY26MAYFUT`). The server **URL-decodes** once, then looks up that exact string in the Fyers snapshot via `LookupByTradingSymbol`. |
| `{interval}` | Candle width. **Supported in this slice:** `1m` → Dhan `interval` `"1"`. Other values (`5m`, `15m`, `25m`, `60m`) map to `"5"`, `"15"`, `"25"`, `"60"` per [Dhan intraday docs](https://dhanhq.co/docs/v2/historical-data/) (same `interval` enum). Unsupported suffix → `400`. |

### Resolution chain (Fyers → Dhan)

**Intent:** the gateway path uses the **application / Fyers symbol universe** (`contract/fyers/` — see [02](02-instrument-contracts-snapshot.md)); the **Dhan HTTP body** is built only from **`contract/dhan/`** rows and mappers (same spec).

1. Decode `{trading_symbol}` → string `S`.
2. Load **Fyers** snapshot: `contract/fyers/<YYYYMMDD>/` segment CSVs (see `internal/contracts/fyers`). Find row(s) with `LookupByTradingSymbol(S)`. If none → **`404`** (`unknown_trading_symbol`).
3. From that row read **`script_code`** (column index **12**, `IdxScriptCode` in code).
4. Load **Dhan** snapshot: `contract/dhan/<YYYYMMDD>/` (compact + detailed per feature `02`). Find compact row where **`SEM_SMST_SECURITY_ID`** equals `script_code` (trimmed). If none → **`404`** (`dhan_security_not_found`) — documents the **cross-broker assumption** that Fyers `script_code` aligns with Dhan’s security id in the compact master.
5. From the Dhan compact row derive **`securityId`**, **`exchangeSegment`**, **`instrument`** for the Dhan JSON body (see **Dhan segment mapper** below). If mapping is unknown → **`422`** (`unsupported_segment`).

### Time window (Dhan `fromDate` / `toDate`)

- **Timezone:** **`Asia/Kolkata` (IST)** — cash and listed derivatives sessions are defined in IST; all “today” boundaries use this location.
- **`fromDate`:** calendar **today** in IST at **09:00:00**, formatted `YYYY-MM-DD 15:04:05` (Go reference layout) i.e. `2006-01-02 15:04:05`.
- **`toDate`:** **now** in IST, same string format (no artificial end-of-day clamp in v1 unless product adds it later).
- Dhan accepts these as `fromDate` / `toDate` on [`POST /v2/charts/intraday`](https://dhanhq.co/docs/v2/historical-data/) (see official request example).

### Snapshot date (`<YYYYMMDD>`)

- **Default:** if env **`CONTRACT_SNAPSHOT_DATE`** is **set** (e.g. `20260504`), use that string for **both** trees.
- **Roots:** **`CONTRACT_FYERS_DIR`** and **`CONTRACT_DHAN_DIR`** are paths **under the module root** (defaults: `contract/fyers`, `contract/dhan`). Use them when a BOD tool writes Dhan under e.g. **`pkg/contracts/dhan`** but Fyers under **`contract/fyers`**.
- **If `CONTRACT_SNAPSHOT_DATE` unset:** take the **lexicographically greatest** `YYYYMMDD` under each root **only if they match**; if they differ, fail fast at startup (misaligned snapshots).
- Implementation source of truth: `internal/gateway` (or `internal/config`) helper used when wiring catalogs.

### Error behaviour (summary)

| Condition | HTTP | Notes |
| --------- | ---- | ----- |
| Unknown `trading_symbol` in Fyers | `404` | |
| No Dhan compact row for `script_code` | `404` | Cross-broker mismatch |
| Unsupported exchange/segment combo | `422` | Extend mapper + spec when adding segments |
| Dhan API auth / upstream error | `502` or mapped `4xx` | Do not leak tokens |

---

## Vendor (Dhan)

Official: [Historical data — Intraday](https://dhanhq.co/docs/v2/historical-data/)

```bash
curl --request POST \
  --url https://api.dhan.co/v2/charts/intraday \
  --header 'Accept: application/json' \
  --header 'Content-Type: application/json' \
  --header 'access-token: <JWT>' \
  --data '{}'
```

### Request JSON (structure)

```json
{
  "securityId": "1333",
  "exchangeSegment": "NSE_EQ",
  "instrument": "EQUITY",
  "interval": "1",
  "oi": false,
  "fromDate": "2024-09-11 09:30:00",
  "toDate": "2024-09-15 13:00:00"
}
```

| Field | Source in this feature |
| ----- | ---------------------- |
| `securityId` | Dhan compact `SEM_SMST_SECURITY_ID` (same as Fyers `script_code` after join). |
| `exchangeSegment` | Mapped from `SEM_EXM_EXCH_ID` + `SEM_SEGMENT` (see below). |
| `instrument` | `SEM_INSTRUMENT_NAME` when it matches [Dhan annexure — Instrument](https://dhanhq.co/docs/v2/annexure/#instrument) (`EQUITY`, `FUTIDX`, …). |
| `interval` | From path `{interval}` → Dhan enum string `1` / `5` / `15` / `25` / `60`. |
| `oi` | `false` unless product enables OI later. |
| `fromDate` / `toDate` | IST window above. |

### Auth

- Header **`access-token`**: same as **[01 — Dhan market feed adapter](../01-dhan-market-feed-adapter.md)** — prefer **`builds/dhan.access.token.json`** (OAuth + renew via `internal/dhanauth`); or override **`DHAN_ACCESS_TOKEN`**. **Never log** the token.
- **`LISTEN_ADDR`**: optional bind address (default `:8080`). **`cmd/server -p <port>`** (e.g. `-p 7706` → `:7706`) overrides `LISTEN_ADDR` when set; a value containing `:` is used as the full address (e.g. `127.0.0.1:7706`).

### Dhan segment mapper (v1 minimal table)

Map **compact** columns **`SEM_EXM_EXCH_ID`** + **`SEM_SEGMENT`** → Dhan API **`exchangeSegment`** ([annexure](https://dhanhq.co/docs/v2/annexure/#exchange-segment)):

| `SEM_EXM_EXCH_ID` | `SEM_SEGMENT` | `exchangeSegment` |
| ----------------- | --------------- | ------------------- |
| `NSE` | `E` | `NSE_EQ` |
| `NSE` | `D` | `NSE_FNO` |
| `NSE` | `C` | `NSE_CURRENCY` |
| `BSE` | `E` | `BSE_EQ` |
| `BSE` | `D` | `BSE_FNO` |
| `BSE` | `C` | `BSE_CURRENCY` |
| `MCX` | `M` (and other MCX rows in compact) | `MCX_COMM` |

`instrument` is taken from **`SEM_INSTRUMENT_NAME`** when it is a valid annexure instrument code; otherwise return `422`.

---

## Response (gateway)

Normalize Dhan intraday JSON (`open`, `high`, `low`, `close`, `volume`, `timestamp`, optional `open_interest`) into a **stable gateway envelope** (field names and types documented in `internal/normalize` / OpenAPI when added). Raw Dhan arrays should not be exposed without versioning.

---

## Contract file inputs (repo paths)

| Vendor | Path pattern | Loader |
| ------ | ------------- | ------ |
| Fyers | `contract/fyers/<YYYYMMDD>/*.csv` (repo root) | `internal/contracts/fyers` — `LoadSymDetailsDir` |
| Dhan | `contract/dhan/<YYYYMMDD>/` (needs `compact.csv` + detailed parts per `02`) | `internal/contracts/dhan` — `LoadCatalog` |

---

## Scope

- `GET /api/v1/{trading_symbol}/ohlcv/{interval}` for supported intervals.
- Resolver + Dhan HTTP client + IST window + snapshot date rule + segment mapper v1.

## Out of scope

- WebSocket market feed (parent `01`).
- Writing OHLCV to a database or file cache.
- Other vendors; additional `exchangeSegment` rows beyond the v1 table (add mapper + spec row first).

## Implementation checklist

- [x] Spec complete (this file).
- [x] `internal/gateway` resolution + segment map + snapshot date helper.
- [x] `internal/adapters/dhan` intraday HTTP client.
- [x] `internal/httpapi` route + `internal/normalize` response shape.
- [x] `cmd/server` wiring and `go test` with fixtures (no live token in default tests).
