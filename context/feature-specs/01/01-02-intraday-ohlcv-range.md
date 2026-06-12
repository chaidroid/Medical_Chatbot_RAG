# 01-02 — Intraday OHLCV range (query `from` / `to`, Dhan vendor + gateway)

Read `AGENTS.md` before starting.

Related: **[01-01 — Intraday OHLCV (today window)](01-01-intraday-ohlcv.md)** uses a fixed IST “today 09:00 → now” window on `GET .../ohlcv/{interval}`. **01-02** is a **separate** route with explicit **`from`** and **`to`** query parameters, still backed by Dhan **`POST /v2/charts/intraday`** (`fromDate` / `toDate`).

---

## Gateway (client-facing)

| Method | Path | Role |
| ------ | ---- | ---- |
| `GET` | `/api/v1/{trading_symbol}/ohlcv-range/{interval}?from=&to=` | Minute OHLCV for `{trading_symbol}` over the IST window given by `from` and `to` |

### Path parameters

Same as **01-01** for `{trading_symbol}` and `{interval}` (Fyers trading symbol URL-encoded; supported interval slugs and Dhan `interval` enum mapping unchanged). See [01-01](01-01-intraday-ohlcv.md) § Path parameters and § Resolution chain.

### Query parameters

| Param | Required | Definition |
| ----- | -------- | ---------- |
| `from` | **Yes** | Start of range as **compact IST datetime**: `YYYYMMDDTHHmmss` (Go layout `20060102T150405`). Example: `20260504T090000` = 4 May 2026, 09:00:00 **Asia/Kolkata**. **Seconds are required** (six digits after `T`). |
| `to` | **Yes** | End of range, same format and timezone rules as `from`. |

**Format note:** `20260504T090000` is **ISO 8601 basic** combined date and time: date `YYYYMMDD`, literal `T`, time `HHmmss` without colons. It is **not** RFC3339 with offset (no `Z`, no `+05:30`). The API **always interprets** the string as **wall time in `Asia/Kolkata` (IST)** and converts to Dhan’s required `fromDate` / `toDate` strings `YYYY-MM-DD HH:MM:SS` in that same location.

URL examples (encode `%` as needed in clients):

- `GET /api/v1/NSE%3ANIFTY25MAYFUT/ohlcv-range/1m?from=20260504T090000&to=20260504T153000`

### Time window (Dhan `fromDate` / `toDate`)

- **Timezone:** **`Asia/Kolkata` (IST)** — same as **01-01**.
- **`fromDate` / `toDate`:** derived from parsed `from` / `to`, formatted `2006-01-02 15:04:05` in IST for the Dhan JSON body.
- **Ordering:** `from` must be **≤** `to` in IST; otherwise **`400`** (`from_after_to`).
- **Span cap:** the gateway rejects ranges whose duration exceeds **75 × 24 hours** (product limit for 01-02). Response **`400`** (`intraday_range_exceeded`).

### Error behaviour (additional to 01-01)

| Condition | HTTP | JSON `error` |
| --------- | ---- | ------------- |
| Missing `from` | `400` | `missing_from` |
| Missing `to` | `400` | `missing_to` |
| `from` not parseable | `400` | `bad_from` |
| `to` not parseable | `400` | `bad_to` |
| `from` after `to` | `400` | `from_after_to` |
| Span &gt; 75 days | `400` | `intraday_range_exceeded` |

All other resolution and upstream errors match **01-01** (`unknown_trading_symbol`, `dhan_security_not_found`, `unsupported_segment`, `bad_interval`, Dhan `502` / passthrough `4xx`).

---

## Vendor (Dhan)

Same as **01-01**: [`POST /v2/charts/intraday`](https://dhanhq.co/docs/v2/historical-data/) with `fromDate` / `toDate` populated from the query window.

---

## Response (gateway)

Same normalized envelope as **01-01** (`internal/normalize`).

---

## Scope

- `GET /api/v1/{trading_symbol}/ohlcv-range/{interval}` with required `from` and `to` in compact IST form.
- Reuse resolver, Dhan client, and normalizer from **01-01**; add parsing, validation, and route registration.

## Out of scope

- Changing **01-01** default window behaviour.
- Alternate datetime formats in query (e.g. RFC3339) unless a later version adds them explicitly.
- Caching or persistence.

## Smoke (manual, live token)

With **`cmd/server`** running and a valid Dhan token, from the Foundry repo root:

| Script | Notes |
| ------ | ----- |
| `scripts/smoke/v1/ohlcv-range.sh` | Base URL: **`TEST_URL`** env &gt; **`BASE_URL`** env &gt; **`TEST_URL=`** in module-root **`config.ini`** &gt; `http://127.0.0.1:8080`. Then `INTERVAL`, **`FROM`**, **`TO`** (compact IST `YYYYMMDDTHHmmss`; defaults sample session slice). |
| `scripts/smoke/v1/ohlcv-range.ps1` | Same resolution as `.sh`; optional **`-BaseUrl`** overrides env and `config.ini`. **`-Interval`**, **`-From`**, **`-To`**. |

Each script: **`GET /healthz`**, a few **`symbol-lookup`** probes, **`GET .../ohlcv-range/{interval}?from=&to=`** for the same symbol list as **`scripts/smoke/v1/ohlcv`**, then one request **without** `to=` expecting **`400`** `missing_to`.

---

## Implementation checklist

- [x] Spec complete (this file).
- [x] `internal/gateway` — `ParseISTCompactDateTime`, `ValidateIntradayQueryRange`, `ResolveIntradayFromCompactRange`, tests.
- [x] `internal/httpapi` — `RegisterOHLCVRangeRoutes`, shared `serveDhanIntraday`, extended `writeOHLCVError`.
- [x] `cmd/server` wiring.
- [x] Smoke scripts: `scripts/smoke/v1/ohlcv-range.ps1`, `scripts/smoke/v1/ohlcv-range.sh`.
