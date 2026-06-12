# 08 — Fyers Data API adapter (`/api/v3`)

Read `AGENTS.md` before starting.

**Siblings:** [01-01 — Intraday OHLCV (Dhan)](01/01-01-intraday-ohlcv.md), [07 — XTS `/api/v2`](07-xts-market-data-adapter.md), [02 — Contract snapshots](02-instrument-contracts-snapshot.md).

## Product

- **`/api/v1`** remains **Fyers CSV + Dhan charts** when `[vendors] DHAN=1`.
- **`/api/v2`** remains **XTS Marketdata** when enabled.
- **`/api/v3`** is **Fyers MyAPI v3 Data** (historical/intraday candles) using the same **Fyers `trading_symbol`** as path input (e.g. `NSE:RELIANCE-EQ`).

## REST (Fyers)

- **Host (default):** `https://api-t1.fyers.in` — configurable via **`FYERS_DATA_BASE_URL`** (env) or **`vendorkeys.ini`** / optional `config.ini` (see `internal/config`).
- **History:** `GET {base}/data/history` with query parameters (see [Fyers sample / community](https://fyers.in/community)): `symbol`, `resolution` (minute width as string, e.g. `1` for 1m), `date_format` (`0` = epoch seconds), `range_from`, `range_to`, `cont_flag` (`1`).
- **Auth:** HTTP header **`Authorization: {APP_ID}:{ACCESS_TOKEN}`** (lowercase `authorization` accepted by server).

## Gateway routes (Foundry)

| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/api/v3/{trading_symbol}/ohlcv/{interval}` | IST window: today **09:00** through **now** (same as 01-01). Interval slugs aligned with v1 Dhan: `1m`, `5m`, `15m`, `25m`, `60m`. |
| GET | `/api/v3/{trading_symbol}/ohlcv-range/{interval}?from=&to=` | Compact IST `YYYYMMDDTHHmmss`; same span cap / validation as 01-02. |
| GET | `/api/v3/symbol-lookup?q=` | Prefix search over **`contract/fyers`** snapshot (EQ/FUT filter); same limits as v1. |

## Configuration

| Source | Keys |
| ------ | ---- |
| `[vendors]` | `FYERS=1` mounts `/api/v3`. |
| Env | `FYERS_ENABLED=1` forces Fyers API on (same pattern as `XTS_ENABLED`). |
| `vendorkeys.ini` | `FYERS_APP_ID`; access token via `FYERS_ACCESS_TOKEN` and/or **`builds/fyers.access.token.json`** from **`cmd/fyers-auth`**; `FYERS_SECRET_KEY` for OAuth; optional `FYERS_DATA_BASE_URL` (override default data host). |
| At least one vendor | **`DHAN`**, **`XTS`**, or **`FYERS`** must be enabled (ini + env rules combined in `config.Load`). |

## JSON contract

Normalized **`candles`** match **`normalize.IntradayResponse`** (same shape as v1/v2): `t` Unix epoch seconds, `o/h/l/c/v`, optional `oi`.

## Errors

| HTTP | `error` / body | When |
| ---- | ---------------- | ---- |
| 404 | `unknown_trading_symbol` | No Fyers CSV row for symbol. |
| 400 | `bad_interval`, `missing_from`, `missing_to`, `bad_from`, `bad_to`, `from_after_to`, `intraday_range_exceeded` | Same semantics as 01-02. |
| 502 | `fyers_upstream` | Transport / non-JSON upstream failure. |
| 502 | raw upstream body | Fyers returned **4xx/5xx** with body (optional; implementation may normalize). |

Vendor-side non-2xx bodies append to **`server.vendor.log`** (`httplog.AppendVendorHTTPError`).

## OAuth helper: `cmd/fyers-auth`

- **Login URL** matches official **`fyers-apiv3`**: `GET https://api-t1.fyers.in/api/v3/generate-authcode?...`; token exchange: **`POST …/validate-authcode`** with **`appIdHash`** = SHA-256 hex of `client_id:secret_key`.
- **Loopback:** **`127.0.0.1:5050`** (same port as Dhan helper) — register this redirect URI exactly in the Fyers app dashboard.
- **`auth-url`:** optional **`FYERS_OAUTH_REDIRECT_URI`** / **`FYERS_OAUTH_STATE`** when printing the URL only; **`consume`** accepts **`FYERS_OAUTH_AUTH_CODE`** or **`--auth-code`**.

## Out of scope (phase 2)

- `GET /api/v3/dvnvs*`
- Automatic Fyers token refresh (re-run **`fyers-auth`** or set **`FYERS_ACCESS_TOKEN`** when the JWT expires).
