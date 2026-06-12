# 03 — Symbol lookup (Fyers union, autocomplete)

Read `AGENTS.md` before starting.

Prefix search over **distinct `trading_symbol` values** from the **latest resolved** Fyers snapshot (all eight `SymDetailsStandardFiles` union), for downstream UIs (autocomplete).

**Symbology filter (equity + futures only):** A symbol is returned only if its `trading_symbol` contains the substring `-EQ` (cash equity) or `FUT` (futures). **Listed options are excluded:** symbols with suffix `CE` or `PE` are never returned. Indices and other products without `-EQ` / `FUT` are excluded.

## Gateway

| Method | Path | Role |
| ------ | ---- | ---- |
| `GET` | `/api/v1/symbol-lookup` | List symbols whose Fyers `trading_symbol` **starts with** `q`, after the symbology filter above (ascending). |

### Query parameters

| Param | Required | Default | Notes |
| ----- | -------- | ------- | ----- |
| `q` | yes | — | Prefix, trimmed (e.g. `NSE:RELIANCE`, `MCX:GOLD`). Case-sensitive. Shorter prefixes match more names (e.g. `NSE:RELI` also matches `NSE:RELINFRA-EQ`). Only **`-EQ`** and **`FUT`** instruments qualify; no **CE** / **PE** options. |
| `limit` | no | `10` | Max results **after** filtering; capped at **500** (`?limit=100` when you need more). |

### Responses

- **200** — JSON: `query`, `snapshot_date` (YYYYMMDD), `symbols` (sorted ascending), `returned_count`.
- **400** — `missing_query` or `bad_limit`.
- **404** — `symbol_not_found` when no symbol has prefix `q`.
- **500** — `catalog_unavailable`.

Data source today: CSVs under `contract/fyers/<date>/` (same snapshot date as OHLCV). Later: Postgres-backed implementation can keep this route contract-stable.

## Implementation

- `internal/contracts/fyers` — `TradingSymbolsWithPrefix` over `SymCatalog.ByTradingSymbol` keys; `IsEquityOrFutureSymbology` (`-EQ` or `FUT`, not `CE`/`PE` suffix).
- `internal/httpapi/symbol_lookup.go` — route registration.
- `cmd/server` — register alongside OHLCV.

## Checklist

- [x] `GET /api/v1/symbol-lookup?q=…`
- [ ] Optional: integration test against minimal Fyers fixture dir
- [ ] Postgres partition + swap reader (future)
