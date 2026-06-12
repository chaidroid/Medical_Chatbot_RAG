# 02 — Instrument contract snapshots (Dhan + Fyers)

Read `AGENTS.md` before starting.

Reference **symbol / scrip master** files are vendored under **`contract/<vendor>/<YYYYMMDD>/`** (UTC snapshot date). This is **not** live market data storage (see `context/architecture.md`).

### Roles (product)

| Vendor tree | Purpose |
| ----------- | ------- |
| **`contract/fyers/`** | **Application symbol lookups** — canonical reference for the **frontend and backend** (Fyers-style `trading_symbol`, `script_code`, segment files, etc.). Use this when resolving what the user or UI means by a symbol. |
| **`contract/dhan/`** | **Dhan API request construction** — authoritative for **building calls to Dhan** (`securityId` / `SEM_SMST_SECURITY_ID`, `exchangeSegment`, `instrument`, and other fields Dhan expects). |
| **`contract/xts/`** | **XTS /api/v2** — master instruments from [Techfane XTS_MasterInstruments/csv](https://github.com/TechfaneTechnologies/XTS_MasterInstruments/tree/main/csv); see **`internal/contracts/xts`**, **`cmd/refresh-xts-contracts`**, and feature spec **[07 — XTS market data adapter](07-xts-market-data-adapter.md)**. |

Features that call Dhan may still **join** Fyers → Dhan (e.g. accept a Fyers `trading_symbol` in the gateway path, map through `script_code`, then load Dhan rows) — but the **meaning** of the two trees stays: Fyers = app symbol universe; Dhan = vendor payload shape.

---

## Dhan (`contract/dhan/<YYYYMMDD>/`)

Dhan publishes combined CSV masters (see [Instrument List](https://dhanhq.co/docs/v2/instruments/)). **Use these files to build Dhan REST/WebSocket request parameters**, not as the primary Fyers-facing symbol list.

| File | Constant (`internal/contracts/dhan`) | URL constant |
| ---- | -------------------------------------- | ------------ |
| `compact.csv` | `ContractFileCompact` | `ScripMasterCompactURL` |
| `detailed1.csv` | `ContractFileDetailed1` | (split from detailed download) |
| `detailed2.csv` | `ContractFileDetailed2` | (split from detailed download) |

- **Detailed source:** `ScripMasterDetailedURL` → split per `SplitRule` in `split.go` / `SplitDetailedToDir` in `split_detailed.go` (same header on both parts; data rows `[0,n/2)` and `[n/2,n)` in original order).

**Go API:** `LoadCatalog(dir)`, `Catalog` lookups (`LookupDetailedBySecurityID`, `LookupDetailedBySymbol`, `LookupCompactBySecurityID`), types `DetailedInstrument` / `CompactInstrument`.

**CLI:** `go run ./cmd/refresh-dhan-contracts` — writes `contract/dhan/<YYYYMMDD>/` (flags `-date`, `-out`, `-force`).

---

## Fyers (`contract/fyers/<YYYYMMDD>/`)

**Use these files for frontend and backend symbol lookups** (display names, Fyers tokens, `trading_symbol`, `script_code`, segment coverage). They are **not** the source of Dhan’s `securityId` / segment enums until you explicitly map into the Dhan tree (as in `01-01`).

Fyers publishes **segment CSVs** (no header row) from **`https://public.fyers.in/sym_details/`** — confirmed HTTP 200 for:

| File | Segment (typical) |
| ---- | ----------------- |
| `NSE_CM.csv` | NSE capital market |
| `NSE_FO.csv` | NSE F&O |
| `NSE_CD.csv` | NSE currency derivatives |
| `BSE_CM.csv` | BSE capital market |
| `BSE_FO.csv` | BSE F&O |
| `BSE_CD.csv` | BSE currency derivatives |
| `MCX_COM.csv` | MCX commodity |
| `NSE_COM.csv` | NSE commodity |

`MCX_FO.csv` currently returns **404** — not in the standard set (re-check periodically).

### Fyers CSV column map (spec only — not in files)

Downloaded Fyers `sym_details` files **do not include a header row**. The line below is a **virtual header** for reading the spec and aligning code; **do not** prepend it to vendored CSVs or to files produced by `refresh-fyers-contracts`.

```text
fytoken,name,instrument_type,lot_size,tick_size,isin,trading_sessions,last_updated,expiry_or_epoch,trading_symbol,meta_10,meta_11,script_code,short_symbol,underlying_or_ref_id,strike,option_type,underlying_fytoken,extra_18,extra_19,extra_20
```

**Sample data row** (from `NSE_FO.csv` style; illustrative only — same 21 fields as the virtual header, no header line in the real file):

```text
101126052666071,NIFTY 26 May 26 FUT,11,65,0.1,,0915-1530|1815-1915:,2026-04-30,1779789600,NSE:NIFTY26MAYFUT,10,11,66071,NIFTY,26000,-1.0,XX,101000000026000,None,0,0.0
```

| Index | Name | Notes |
| ----- | ---- | ----- |
| 0 | `fytoken` | Primary Fyers instrument token (string of digits). |
| 1 | `name` | Human-readable name / series description. |
| 2 | `instrument_type` | Numeric type code in the file (segment-specific). |
| 3 | `lot_size` | Lot / quantity field as published. |
| 4 | `tick_size` | Minimum price step. |
| 5 | `isin` | ISIN when applicable; often empty on derivatives. |
| 6 | `trading_sessions` | Session window text from file (often pipe-separated time ranges plus suffix). |
| 7 | `last_updated` | File’s last-updated style date (e.g. `2026-04-30`). |
| 8 | `expiry_or_epoch` | Segment-dependent: may be empty (e.g. many CM rows) or a numeric epoch-style token (e.g. F&O). |
| 9 | `trading_symbol` | Fyers API symbol string (e.g. `NSE:RELIANCE-EQ`, `NSE:NIFTY26MAYFUT` in the sample above). |
| 10 | `meta_10` | Numeric auxiliary (see samples); treat as opaque unless Fyers documents. |
| 11 | `meta_11` | Numeric auxiliary. |
| 12 | `script_code` | Script / internal code (digits). |
| 13 | `short_symbol` | Short symbol (e.g. `RELIANCE`, `BANKNIFTY`). |
| 14 | `underlying_or_ref_id` | Underlying or reference id (e.g. `-1.0` or numeric id). |
| 15 | `strike` | Strike; `-1` / sentinel when not an option. |
| 16 | `option_type` | e.g. `XX` when not applicable. |
| 17 | `underlying_fytoken` | Underlying’s Fyers token (may repeat col 0 style id). |
| 18 | `extra_18` | e.g. `None` in samples. |
| 19 | `extra_19` | Numeric flag in samples. |
| 20 | `extra_20` | Numeric in samples. |

Rows are comma-separated; use `encoding/csv` for parsing (quoted fields, etc.). If Fyers changes column order, update this table and `internal/contracts/fyers/columns.go` together.

**Go API (`internal/contracts/fyers`):** `SymDetailsBaseURL`, `SymDetailsStandardFiles`, `LoadSymDetailsDir(dir, opts)`, `SymCatalog.LookupByFYToken`, `LookupByTradingSymbol`, `SegmentRowCounts`. Row layout uses index constants in `columns.go` (e.g. `IdxFYToken`, `IdxTradingSymbol` for strings like `NSE:RELIANCE-EQ`).

**CLI:** `go run ./cmd/refresh-fyers-contracts` — downloads all `SymDetailsStandardFiles` into `contract/fyers/<YYYYMMDD>/` (flags `-date`, `-out`, `-force`).

---

## Implementation checklist

- [x] `contract/dhan/<date>/` — compact + split detailed; loader + `cmd/refresh-dhan-contracts`
- [x] `contract/fyers/<date>/` — eight segment CSVs; loader + `cmd/refresh-fyers-contracts`
- [x] Tests: Dhan `testdata/minimal`; Fyers `testdata/minimal` (single `NSE_CM.csv`); optional production tests when snapshot dirs exist

## Check when done

- `go test ./...` passes
- `go run ./cmd/refresh-dhan-contracts` and `go run ./cmd/refresh-fyers-contracts` populate loadable trees
- Large trees: prefer Git LFS or CI download if repo size matters
