# 06 — Redis-backed DVNVS intraday cache

Read `AGENTS.md` before starting.

Related: **[04 — DVNVS](04-delta-volume-notional-value-scanner.md)** (API shape and notional filter); **[01-01 — Intraday OHLCV](01/01-01-intraday-ohlcv.md)** (Dhan intraday window and normalization).

## Goal

**Default behaviour:** when Redis is **reachable** at process start, **every DVNVS request** (`GET /api/v1/dvnvs/...` and **`GET /api/v1/dvnvs-multi`**) **reads normalized 1m candles from Redis first**. Only on **cache miss** or **read error** does the gateway call **Dhan** `POST /v2/charts/intraday`, then **writes** Redis so the next poll (e.g. frontend every **1s**) stays on Redis.

Fast UI polling must **not** hammer Dhan; Redis is the hot path.

## Configuration

| Source | Key | Meaning |
| ------ | --- | ------- |
| Env **`REDIS_URL`** | — | If non-empty, **wins** over `config.ini`. |
| Module-root **`config.ini`** | **`REDIS_URL=`** | Redis URL (`redis://host:port/db`). |
| **Default (both unset)** | — | **`redis://127.0.0.1:6379/0`** — try **local** Redis; if ping fails, gateway runs **without** cache (see Startup). |
| Env **`REDIS_DISABLED=1`** | — | **Skips** Redis entirely (no PING, no poller, no default URL) — use when you want pure Dhan without editing `config.ini`. |
| Env or **`config.ini`** | **`DVNVS_REDIS_POLL_SECS`** | Seconds between **poller ticks** for the basket union (default **30**). Each tick only calls Dhan for a **rotating batch** of symbols; the rest serve from Redis until their turn. Env wins. |

Copy from **`config.example.ini`**; production may set **`REDIS_URL`** to a remote host (e.g. team Redis on **`122.x:7708`**).

## Startup

1. Parse **`REDIS_URL`** (env → `config.ini` → **default localhost**).
2. **`PING` Redis** (5s timeout).  
   - **OK:** attach cache client to DVNVS deps, log that cache is on, start **basket poller**.  
   - **Fail:** log **warning**, **no** Redis client — all DVNVS traffic uses **Dhan only** (same as pre-Redis).

There is no separate “enable” flag: **reachable Redis ⇒ cache is used; unreachable ⇒ degraded mode.**

## Data model

| Item | Value |
| ---- | ----- |
| Key | `foundry:dvnvs:1m:{YYYYMMDD_IST}:{trading_symbol}` |
| Value | JSON: `trading_symbol`, `interval`, `candles[]` (normalized contract), `fetched_at_unix` |
| TTL | **72h** (refreshed by poller and on-demand **SET** after Dhan) |

**Session date** is the **IST calendar day** of `now` when the key is read/written. **Notional threshold** is **not** in the key — one candle series per symbol per session serves **all** thresholds.

## Request path (per symbol)

1. If Redis client **nil** → Dhan only (legacy).
2. **`GET`** cache key for `(session_date, symbol)`.
3. **Hit** → `filterDVNVSHits` in-process → row JSON.
4. **Miss / error** → Dhan intraday → normalize → **`SET`** Redis (TTL) → filter → row JSON.

## Background poller

- **Symbols:** distinct union of all **`contract/constituents/*.csv`** rows (cap **5000**).
- **Interval:** **`DVNVS_REDIS_POLL_SECS`** (minimum enforced **3s** in code).
- **Concurrency:** **4** parallel Dhan calls per tick (rate limit friendly).
- **Purpose:** keep the superset warm so **dvnvs-multi** and basket scans hit Redis after the first wave.

## Implementation index

| Area | Location |
| ---- | -------- |
| Redis client + get/set | `internal/dvnvscache/redis.go` |
| DVNVS cache-first + concurrency | `internal/httpapi/dvnvs.go` |
| Basket union | `internal/httpapi/dvnvs_union.go` |
| Poller | `internal/httpapi/dvnvs_poller.go` |
| Config (`REDIS_URL`, default, poll secs) | `internal/config/config.go` |
| Wire + ping + poller start | `cmd/server/main.go` |

## Checklist

- [x] Config: env + INI + default localhost URL
- [x] Cache-first DVNVS; Dhan on miss; **SET** after fetch
- [x] Poller for `contract/constituents/*.csv` union
- [x] Ping-gated enable; degraded mode if Redis down
