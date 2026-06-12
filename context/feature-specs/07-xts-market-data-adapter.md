# 07 — XTS market data adapter (`/api/v2`)

Read `AGENTS.md` before starting.

**Sibling specs:** [02 — Instrument contract snapshots](02-instrument-contracts-snapshot.md) (adds XTS CSV tree), [01-01 — Intraday OHLCV](01/01-01-intraday-ohlcv.md) (v1 Dhan path), [04 — DVNVS](04-delta-volume-notional-value-scanner.md), [08 — Fyers `/api/v3`](08-fyers-market-data-adapter.md).

## Product

- **`/api/v1/...`** stays **Fyers catalog + Dhan charts** (unchanged).
- **`/api/v2/...`** is **XTS-backed** for the same REST shapes where possible: clients keep **Fyers-style** `trading_symbol` in paths (e.g. `NSE:RELIANCE-EQ`).
- **Frontend feed switch:** use **`/api/v1`** vs **`/api/v2`** base URL, or read **`GET /api/v1/meta`** for `{ "v2_available": true, "v2_base_path": "/api/v2" }`.
- **Scope (07):** REST only — login, intraday OHLC GET, symbol prefix lookup, OHLCV + range + DVNVS parity. **No** Socket.IO / WebSocket live feed in this spec.

## Instrument masters (Techfane CSV)

Source: [TechfaneTechnologies/XTS_MasterInstruments/csv](https://github.com/TechfaneTechnologies/XTS_MasterInstruments/tree/main/csv).

Vendored layout: **`contract/xts/<YYYYMMDD>/`** with the same dated folder convention as Fyers/Dhan.

CSV header (example): `ExchangeSegment`, `ExchangeInstrumentId`, …, `NameWithSeries`, …

**Canonical app key:** `{exchangePrefix}{NameWithSeries}` with a colon after the exchange prefix, matching Fyers style:

| `ExchangeSegment` prefix | Trading symbol prefix |
| ------------------------- | ---------------------- |
| NSECM, NSEFO, NSECD, NSECO | `NSE:` |
| BSECM, BSEFO, BSECD | `BSE:` |
| MCXFO | `MCX:` |
| NCDEX | `NCDEX:` |

Example: `NSECM` + `RELIANCE-EQ` → **`NSE:RELIANCE-EQ`**.

**CLI:** `go run ./cmd/refresh-xts-contracts` — downloads segment CSVs from GitHub **raw** into `contract/xts/<date>/` (`-date`, `-out`, `-force`).

## Symphony XTS Marketdata (REST)

Official doc: [Marketdata API](https://developers.symphonyfintech.in/doc/marketdata/).

### Auth

- **POST** `{baseURL}/auth/login` with JSON `{ "appKey", "secretKey" }`.
- Response is a wrapper array; read `result.token` (JWT).
- Subsequent calls: header **`authorization: <token>`** (lowercase name per doc examples).

`baseURL` default: `https://developers.symphonyfintech.in/apibinarymarketdata` — **brokers use their own host** (same REST paths under **`/apibinarymarketdata`**, not the browser dashboard URL). Precedence: env **`XTS_BASE_URL`**, then `config.ini` **`XTS_BASE_URL=`**, then **`vendorkeys.ini`** **`XTS_BASE_URL=`**, then default.

### Intraday OHLC

- **GET** `{baseURL}/instruments/ohlc` query params: `exchangeSegment` (numeric enum), `exchangeInstrumentID`, `startTime`, `endTime`, `compressionValue`.
- **Times:** `MMM DD YYYY HHMMSS` in **IST wall time** (e.g. `Jan 27 2025 090000`).
- **Compression:** minute bars use numeric seconds (`60` = 1m, `300` = 5m, …); daily `D`, weekly `W`, monthly `M` per doc.
- **Product limits (doc):** archived intraday for **NSECM / BSECM**; **FO** only for **currently traded** contracts — expired FO may error; surface as JSON `error` codes on v2 (`xts_ohlc_unsupported`, `xts_upstream`, etc.).

### Response wire

Wrapper array with `result.dataReponse` (**typo preserved** by upstream) — pipe-separated: `epoch|open|high|low|close|volume|openInterest|`. Multiple candles may appear as **multiple pipe groups** in one string; parser splits on `|` into chunks of 7 fields.

## Server configuration

| Source | Keys |
| ------ | ---- |
| `config.ini` **`[vendors]`** | `DHAN=1` (default when section omitted) loads Dhan token and **Dhan-backed** `/api/v1` routes. `DHAN=0` skips Dhan OAuth entirely (XTS-only dev). `XTS=1` mounts `/api/v2` (same as env `XTS_ENABLED=1`). At least one of DHAN or XTS must be enabled. |
| `vendorkeys.ini` | `XTS_APP_KEY`, `XTS_SECRET_KEY`, optional `XTS_BASE_URL` (see `vendorkeys.example.ini`) |
| Env | `XTS_ENABLED=1` still forces XTS on if `[vendors]` omits `XTS=1`. `XTS_BASE_URL` overrides ini; `CONTRACT_XTS_DIR` (path under module root, default `contract/xts`) |
| Snapshot | With **XTS on**, `ResolveSnapshotDate` requires **Fyers** and **XTS** dated folders to match (and **Dhan** too only when `[vendors] DHAN=1`). Or set **`CONTRACT_SNAPSHOT_DATE`**. |

If XTS is off in both ini and env, **v2 routes are not registered** (v1-only deployments).

## API parity (`/api/v2`)

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/api/v2/symbol-lookup` | Same query contract as v1; indexes **XTS-derived** symbols (EQ/FUT filter like Fyers catalog). |
| GET | `/api/v2/{trading_symbol}/ohlcv/{interval}` | IST session window same as v1. |
| GET | `/api/v2/{trading_symbol}/ohlcv-range/{interval}` | `from` / `to` compact IST; same span cap as gateway (75d) unless XTS proves stricter. |
| GET | `/api/v2/dvnvs/{notional_threshold}` | Same JSON as v1. |
| GET | `/api/v2/dvnvs-multi` | Same as v1 including `basket=`. |

**Redis:** DVNVS v2 uses Redis cache keys with prefix `foundry:dvnvs:xts:1m` (per-symbol keys append session date and symbol) so v1 Dhan cache keys are not mixed with XTS payloads.

## Risks

- **OHLC wire format** may vary by broker build; extend parser if new field counts appear.
- **Rate limits:** basket DVNVS on v2 may need tuning (`dvnvsMaxConcurrentXTS`).
