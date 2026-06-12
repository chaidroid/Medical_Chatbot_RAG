# Progress Tracker

Update this file after every meaningful implementation
change.

## Current Phase

- In progress

## Current Goal

- Implement Dhan **WebSocket** market feed: `context/feature-specs/01-dhan-market-feed-adapter.md`

## Completed

- Project initialized
- Backend architecture and code standards aligned (Go gateway)
- Feature spec **02** — instrument snapshots: `context/feature-specs/02-instrument-contracts-snapshot.md`
  - **Dhan:** `contract/dhan/<date>/`, `internal/contracts/dhan`, `cmd/refresh-dhan-contracts`
  - **Fyers:** `contract/fyers/<date>/`, `internal/contracts/fyers`, `cmd/refresh-fyers-contracts`
- Feature spec **01-01** — intraday OHLCV: `context/feature-specs/01/01-01-intraday-ohlcv.md`
  - `GET /api/v1/{trading_symbol}/ohlcv/{interval}`, Fyers col9 → `script_code` → Dhan `SEM_SMST_SECURITY_ID`, IST window, `internal/gateway`, `internal/adapters/dhan` (`dhancharts`), `internal/normalize`, `cmd/server`, tests; smoke: `scripts/smoke/v1/ohlcv.ps1` / `scripts/smoke/v1/ohlcv.sh`
- Feature spec **01-02** — intraday OHLCV range: `context/feature-specs/01/01-02-intraday-ohlcv-range.md`
  - `GET /api/v1/{trading_symbol}/ohlcv-range/{interval}?from=&to=` — compact IST `YYYYMMDDTHHmmss`, 75-day span cap, same Dhan/normalize pipeline as 01-01; smoke: `scripts/smoke/v1/ohlcv-range.ps1` / `scripts/smoke/v1/ohlcv-range.sh`
- Feature spec **03** — symbol lookup: `context/feature-specs/03-symbol-lookup.md`
  - `GET /api/v1/symbol-lookup?q=` prefix search (default **10** results, `limit` up to 500), **EQ/FUT symbology only** (no `CE`/`PE` options), 404 `symbol_not_found`
- Feature spec **04** — DVNVS: `context/feature-specs/04-delta-volume-notional-value-scanner.md`
  - `GET /api/v1/dvnvs/{notional_threshold}?symbol=` and **`GET /api/v1/dvnvs-multi?notional_threshold=&symbol=`** (same scan); up to **250** symbols; optional **`basket=`** loads `contract/constituents/{basket}.csv` (overrides `symbol`); smoke: `scripts/smoke/v1/dvnvs.ps1` / `scripts/smoke/v1/dvnvs.sh`; **dvnvs-multi-only:** `scripts/smoke/v1/dvnvs-multi.sh` / `scripts/smoke/v1/dvnvs-multi.ps1` (optional `DVNVS_SMOKE_BASKET` / `-SmokeBasket`)
  - **Redis:** see feature spec **06**; `REDIS_URL` + `DVNVS_REDIS_POLL_SECS`; cache-first DVNVS; basket-union poller; `internal/dvnvscache`, `dvnvs_poller.go`, `cmd/server`
- Feature spec **05** — CORS: `context/feature-specs/05-cors-http2.md`
  - `CORS_ALLOWED_ORIGINS` (env overrides optional module-root `config.ini`); plain **HTTP/1.1** `ListenAndServe`; handler order: `httplog` -> `httpcors` -> mux
- Feature spec **06** — Redis DVNVS cache: `context/feature-specs/06-redis-dvnvs-intraday-cache.md`
  - **`REDIS_URL`** env → `config.ini` → default **`redis://127.0.0.1:6379/0`**; PING gates use; **cache-first** DVNVS + basket-union poller; `internal/dvnvscache`, `dvnvs_poller.go`, `config.go`, `cmd/server`
- Feature spec **07** — XTS adapter + `/api/v2`: `context/feature-specs/07-xts-market-data-adapter.md`
  - **`[vendors] XTS=1`** and/or **`XTS_ENABLED=1`**, **`[vendors] DHAN=0`** to skip Dhan; **`XTS_APP_KEY` / `XTS_SECRET_KEY`** (`vendorkeys.ini`), **`contract/xts/<date>/`** (`cmd/refresh-xts-contracts`), **`internal/adapters/xts`**, **`internal/contracts/xts`**, gateway **`ResolveXTSOHLC`**, **`normalize.FromXTSOHLCJSON`**, **`GET /api/v2/*`** (OHLCV, range, symbol-lookup, DVNVS), **`GET /api/v1/meta`** feed switch; DVNVS v2 Redis prefix **`foundry:dvnvs:xts:1m`**; smokes: **`scripts/smoke/v2/ohlcv.ps1`** / **`scripts/smoke/v2/ohlcv.sh`**
- Feature spec **08** — Fyers Data API + `/api/v3`: `context/feature-specs/08-fyers-market-data-adapter.md`
  - **`[vendors] FYERS=1`** and/or **`FYERS_ENABLED=1`**; **`FYERS_APP_ID` / `FYERS_ACCESS_TOKEN`** (`vendorkeys.ini`); optional **`FYERS_DATA_BASE_URL`** (default `https://api-t1.fyers.in`); **`internal/adapters/fyersapi`**, gateway **`ResolveFyersHistory`**, **`normalize.FromFyersHistoryJSON`**, **`GET /api/v3/*`** (OHLCV, range, symbol-lookup from Fyers CSV), **`GET /api/v1/meta`** `v3` block; smokes **`scripts/smoke/v3/ohlcv.ps1`** / **`scripts/smoke/v3/ohlcv.sh`**

## In Progress

- None yet.

## Next Up

- `internal/adapters/dhan` WebSocket market feed per `01-dhan-market-feed-adapter.md`

## Open Questions

- Git LFS vs committing large `contract/<vendor>/<date>/` trees
- Exact `clientId` / auth query params per current Dhan Live Market Feed docs
- Re-verify Fyers `sym_details` file list if URLs change (e.g. MCX_FO availability)

## Architecture Decisions

- Symbol masters live under **`contract/<vendor>/<YYYYMMDD>/`**: **Fyers** = app (frontend + backend) symbol lookups; **Dhan** = building Dhan vendor API requests; **XTS** = `/api/v2` instrument IDs + symbol-lookup index; **`/api/v3`** uses Fyers CSV for resolution + **Fyers MyAPI v3** `GET /data/history` via **`internal/adapters/fyersapi`**. Dhan REST charts client: **`internal/adapters/dhan`** package **`dhancharts`** (name clash with **`internal/contracts/dhan`** avoided).

## Session Notes

- Dhan intraday (`cmd/server`): **`builds/dhan.access.token.json`** (or **`DHAN_ACCESS_TOKEN`**) when **`[vendors] DHAN=1`** (default if `[vendors]` omitted). **`[vendors] DHAN=0`** skips Dhan OAuth and Dhan `/api/v1` routes; use **`[vendors] XTS=1`** or **`XTS_ENABLED=1`** for `/api/v2`, or **`[vendors] FYERS=1`** / **`FYERS_ENABLED=1`** for **`/api/v3`**. Contract snapshots: **`contract/fyers`** (+ **`contract/dhan`** when Dhan on); **`contract/xts`** date must match Fyers when XTS is on. **`CONTRACT_SNAPSHOT_DATE`** when trees differ. Optional **`CONTRACT_XTS_DIR`**. **`XTS_BASE_URL`**: env → `config.ini` → **`vendorkeys.ini`** → Symphony default (broker REST root must be **`…/apibinarymarketdata`**, not the web dashboard URL). Fyers v3: **`FYERS_APP_ID` / `FYERS_ACCESS_TOKEN`** in **`vendorkeys.ini`** (or env); **`FYERS_DATA_BASE_URL`** env → `config.ini` → **`vendorkeys.ini`** → default **`https://api-t1.fyers.in`**.
- Smoke scripts: under **`scripts/smoke/`** (`v1` = Dhan `/api/v1`, `v2` = XTS `/api/v2`, `v3` = Fyers `/api/v3`; see **`scripts/smoke/README.md`**). Base URL = **`TEST_URL`** env &gt; **`BASE_URL`** env &gt; module-root **`config.ini`** **`TEST_URL=`** &gt; `http://127.0.0.1:8080` (see **`scripts/smoke/lib/smoke-common.sh`** / **`smoke-common.ps1`**). **`builds/config.ini`** is not read by smokes unless copied to repo root as **`config.ini`**.
- CSV `encoding/csv` must not use `ReuseRecord` when retaining parsed strings in maps (Dhan loader).
