# 04 — Delta volume notional value scanner (DVNVS)

Read `AGENTS.md` before starting.

Related: **[01-01 — Intraday OHLCV](01/01-01-intraday-ohlcv.md)** — this feature **reuses** the same Dhan `POST /v2/charts/intraday` request path with **`interval` = 1m** and the same Fyers → Dhan resolution and IST session window.

---

## Dhan: one security per intraday request

Official [Historical data — Intraday](https://dhanhq.co/docs/v2/historical-data/) documents a **single** `securityId` (plus `exchangeSegment`, `instrument`, …) per `POST /v2/charts/intraday` call. There is **no** documented batch intraday endpoint for many symbols in one HTTP request.

The gateway therefore issues **one Dhan intraday call per requested symbol** (with bounded concurrency). Other Dhan APIs (e.g. market quote OHLC) may accept many instruments at once, but those are **not** full 1m intraday series.

---

## Gateway (client-facing)

| Method | Path | Role |
| ------ | ---- | ---- |
| `GET` | `/api/v1/dvnvs/{notional_threshold}?symbol=…` | Same scan as below: threshold in the **path** segment. |
| `GET` | `/api/v1/dvnvs-multi?notional_threshold=…&symbol=…` | **DVNVS Multi** — identical behaviour and JSON shape; threshold is a **query** param (alias `threshold=`). Same multi-symbol / **basket** rules (max **250** symbols). |

Both routes: for each requested symbol, return every **1-minute** bar today (IST window per 01-01) where **`notional_value = volume × open`** is **≥** the given threshold.

### Parameters

| Param | Definition |
| ----- | ---------- |
| `{notional_threshold}` (path route only) | Non-negative integer (decimal digits only). **Notional cutoff** in the same currency units as Dhan prices × share/lot volume (e.g. `100000000` for 10 crore). Parsed as **base-10 `uint64`**. |
| `notional_threshold` or `threshold` (query, **dvnvs-multi only**, **required**) | Same numeric meaning as path `{notional_threshold}`. If both keys are present, **`notional_threshold`** wins. |
| `basket` (query, optional) | If set, **ignores** `symbol=…` and loads symbols from **`contract/constituents/{basket}.csv`** under the module root (same folder as `go.mod`). Token must be **`[A-Za-z0-9_-]+`** only (e.g. `NIFTY-FNO` → `NIFTY-FNO.csv`). One **Fyers `trading_symbol`** per non-empty line; lines trimmed; `#` starts a comment; blank lines skipped; dedupe preserves first occurrence order. **At most 250** symbols. |
| `symbol` (query, **required** unless `basket` is set, repeatable) | **Fyers `trading_symbol`** values, URL-encoded. Supply **multiple** symbols by repeating `symbol=` and/or comma-separating inside a value (e.g. `symbol=NSE%3AA&symbol=NSE%3AB` or `symbol=NSE%3AA,NSE%3AB`). **At most 250** distinct symbols after trim + dedupe (first occurrence keeps order). |

### Redis cache (optional)

DVNVS **prefers Redis** when the server can connect at startup. Full key schema, defaults, poller, and degraded mode are documented in **[06 — Redis DVNVS intraday cache](06-redis-dvnvs-intraday-cache.md)**.

### Behaviour

1. Resolve symbol list: if **`basket`** is set, read the basket CSV; else parse **`symbol`** query (dedupe, cap **250**).
2. For **each** symbol: **Redis first** when cache is enabled (see **06**); on miss → **Dhan intraday POST** → normalize → **SET Redis** → filter bars.
3. Parallelism: **24** workers when Redis is on; **8** Dhan-wide when Redis is off; **basket=** without Redis stays **sequential** (implementation detail).
4. Per-candle: `notional_value_raw = float64(volume) * open`; keep bars where `notional_value_raw >= notional_threshold`.
5. **Response values:** per bar, `notional_value_raw` is **truncated toward zero** to **3 decimal places** before JSON (filtering still uses the raw product).
6. **Wire format:** each instrument exposes **parallel arrays** `notional_value[]` and `time_hhmmss[]` (same length, index `i` is one bar). No per-bar objects and **no** `timestamp` in the response — less JSON bulk than repeating keys on every hit.

### Response (JSON)

| Field | Type | Notes |
| ----- | ---- | ----- |
| `notional_threshold` | number | Echo path threshold |
| `interval` | string | Always `"1m"` |
| `snapshot_date` | string | Contract snapshot `YYYYMMDD` |
| `instruments` | array | One object per input symbol (same order) |
| `instrument_count` | number | `len(instruments)` |

Each **instrument** row:

| Field | Type | Notes |
| ----- | ---- | ----- |
| `trading_symbol` | string | Echo |
| `notional_value` | array of number | Parallel to `time_hhmmss`; each value is `volume × open` truncated to **3 decimals** (toward zero) |
| `time_hhmmss` | array of string | IST bar start `HHMMSS`, same order/length as `notional_value` |
| `hit_count` | number | `len(notional_value)` (same as `len(time_hhmmss)`) |
| `error` | string | Omitted when OK; otherwise short code (see below). On error, `notional_value` / `time_hhmmss` are empty arrays. |

### Errors

**Request-wide (HTTP 400):**

| Condition | Body |
| --------- | ---- |
| No usable symbols after parse | `{"error":"missing_symbol"}` |
| More than **250** symbols (query list or basket file) | `{"error":"too_many_symbols"}` |
| Invalid **`basket`** token (chars / path tricks) | `{"error":"bad_basket"}` |
| Basket CSV **missing** | `{"error":"basket_not_found"}` |
| Basket file **empty** after parse | `{"error":"basket_empty"}` |
| Basket configured but server has **no module root** | `{"error":"basket_unconfigured"}` (HTTP **500**) |
| Basket file **read** failure (non-missing) | `{"error":"basket_read_error"}` (HTTP **500**) |
| Invalid `{notional_threshold}` (path route) | `{"error":"bad_threshold"}` |
| Missing `notional_threshold` / `threshold` on **dvnvs-multi** | `{"error":"missing_threshold"}` |
| Invalid threshold query value on **dvnvs-multi** | `{"error":"bad_threshold"}` |

**Per instrument (HTTP 200, row `error` field):**

| Code | Meaning |
| ---- | ------- |
| `unknown_trading_symbol` | Fyers lookup failed |
| `dhan_security_not_found` | No Dhan compact row |
| `unsupported_segment` | Segment mapper |
| `bad_interval` | Should not occur (fixed `1m`) |
| `bad_request` | Other resolver error |
| `dhan_error` | Dhan returned 4xx/5xx with body |
| `upstream_error` | Network / non-2xx without usable body |
| `normalize_error` | Response parse/normalize failed |

---

## Frontend response contract

The body is **JSON object field names** (e.g. `notional_threshold`, `instruments`) — these are **not** secret API keys; they are the normal property names so `JSON.parse` / TypeScript types work. The **threshold** you care about is the number in the URL path; the response **repeats** it as `notional_threshold` so the UI can show “filtered at X” without parsing the URL.

**What to read in the UI**

| Need | Field |
| ---- | ----- |
| Cutoff used | `notional_threshold` (number, same as path) |
| Per symbol | `instruments[i].trading_symbol`, `instruments[i].hit_count`, optional `instruments[i].error` |
| Bar series | `instruments[i].notional_value[j]` and `instruments[i].time_hhmmss[j]` — same `j`, bar time in IST only (no epoch in payload) |

**Success example** (parallel arrays; `notional_value` entries are 3-decimal-truncated):

```json
{
  "notional_threshold": 100000000,
  "interval": "1m",
  "snapshot_date": "20260505",
  "instrument_count": 1,
  "instruments": [
    {
      "trading_symbol": "NSE:RELIANCE-EQ",
      "hit_count": 2,
      "notional_value": [444732060, 366733521.6],
      "time_hhmmss": ["091500", "091600"]
    }
  ]
}
```

**Per-symbol failure** (HTTP 200; check `error` on the row):

```json
{
  "notional_threshold": 100000000,
  "interval": "1m",
  "snapshot_date": "20260505",
  "instrument_count": 1,
  "instruments": [
    {
      "trading_symbol": "NSE:NOT_IN_MASTER",
      "hit_count": 0,
      "notional_value": [],
      "time_hhmmss": [],
      "error": "unknown_trading_symbol"
    }
  ]
}
```

**TypeScript types** (approximate; use for `fetch` + `JSON.parse` typing):

```typescript
type DVNVSResponse = {
  notional_threshold: number;
  interval: "1m";
  snapshot_date: string; // YYYYMMDD
  instrument_count: number;
  instruments: DVNVSInstrumentRow[];
};

type DVNVSInstrumentRow = {
  trading_symbol: string;
  hit_count: number;
  notional_value: number[]; // parallel to time_hhmmss; max 3 fraction digits (truncated server-side)
  time_hhmmss: string[]; // IST HHMMSS per bar
  error?: string; // present when that symbol failed (see error table above)
};
```

**UI notes**

- **`notional_value[i]`** pairs with **`time_hhmmss[i]`** only; sort or display by index.
- Format amounts with **up to 3 fraction digits** if desired; the server already truncated float noise.

---

## Constituent baskets (CSV)

| Path | Role |
| ---- | ---- |
| `contract/constituents/{basket}.csv` | Plain text: one `trading_symbol` per line (e.g. `NSE:RELIANCE-EQ`). |

Shipped example: **`NIFTY-FNO.csv`** (trimmed; no blank lines between rows).

---

## Scope

- Up to **250** symbols per request; threshold is caller-defined.
- One Dhan intraday HTTP request per symbol (Dhan API shape).

## Out of scope

- A single Dhan call for 200 intraday series (not documented).
- Persisting scan results.

## Implementation checklist

- [x] Spec (this file).
- [x] `internal/httpapi` multi-symbol parse + parallel scan + IST `time_hhmmss`.
- [x] `GET /api/v1/dvnvs-multi` (threshold in query; alias `threshold=`).
- [x] `basket=` loads `contract/constituents/{basket}.csv` (max **250** symbols; overrides `symbol`).
- [x] `cmd/server` wiring + tests.
- [x] Smoke scripts: `scripts/smoke/v1/dvnvs.ps1`, `scripts/smoke/v1/dvnvs.sh` (path + one multi probe); **`scripts/smoke/v1/dvnvs-multi.sh`**, **`scripts/smoke/v1/dvnvs-multi.ps1`** (multi-only: `missing_threshold` **400**, `notional_threshold`, `threshold=` alias, comma + repeated `symbol=`; optional basket via **`DVNVS_SMOKE_BASKET`** / **`-SmokeBasket`**). Base URL: env **`TEST_URL`** &gt; **`BASE_URL`** &gt; module-root **`config.ini`** `TEST_URL=` &gt; `http://127.0.0.1:8080`; `THRESHOLD` on `.sh`, `-BaseUrl` / `-Threshold` on `.ps1`.
