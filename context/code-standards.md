# Code Standards

## General

- Keep packages **small and single-purpose**; prefer clarity over cleverness.
- Fix **root causes** in adapters or normalization — do not paper over vendor bugs in HTTP handlers.
- **Do not mix concerns**: route registration and JSON encoding stay thin; vendor URLs and auth live only under `internal/adapters/`.
- Match **architecture.md** for folder roles; if you add a concern, update that doc when the change is structural.

## Go

- Target a **current supported Go** release for the repo; use the toolchain directive in `go.mod` when the team pins a version.
- **`context.Context`** is passed into anything that does I/O or bounded work (HTTP client calls, DB-less timeouts, shutdown).
- Prefer **`errors.Is` / `errors.As`** and wrapped errors (`fmt.Errorf("...: %w", err)`) over string matching.
- Use **`encoding/json`** (or a chosen codec) deliberately: decode vendor bodies into **adapter-local structs** first; map to normalized types in `internal/normalize` — do not decode vendor JSON straight into public API types.
- **`go vet`**, **`go test`**, and **`gofmt`** (or `goimports`) are baseline; add staticcheck or golangci-lint if the repo adopts a config.
- Avoid **global mutable state** except narrow process-wide things (e.g. a configured logger); no hidden caches that change correctness without documentation.

## HTTP API (`internal/httpapi`)

- **Validate and parse** path params, query strings, and bodies at the boundary; reject bad input with consistent HTTP status and a small, stable error envelope (document the shape).
- **Handlers stay thin**: bind request → call `internal/gateway` → write normalized response or gateway error; no vendor imports in this package.
- **Versioned paths** under `/api/v1/`; breaking changes require a new version or an explicit compatibility rule documented in architecture context.
- Return **predictable JSON** for success and errors; do not leak vendor response bodies or stack traces to clients in production.

## WebSocket (`internal/ws`)

- Treat connections like **long-lived I/O**: respect `Context` cancellation on shutdown; bounded read/write and heartbeat policy should be explicit.
- Only emit **normalized** message shapes agreed with consumers; do not forward raw vendor frames.
- Document **subscription keys** (instrument, channel, resolution) next to the gateway behavior that backs them.

## Gateway and adapters

- **`internal/gateway`** orchestrates only: pick adapter(s), invoke, normalize, return domain result or error. It does not construct vendor URLs or hold vendor SDK details.
- **`internal/adapters/{vendor}`** owns HTTP paths, query params, headers, retries, and vendor-specific types. Keep retries and timeouts **configurable** and **bounded**.
- **Credentials** for vendors come from config/env; never log tokens or echo them in responses.
- Introducing a **new vendor** means a new adapter package plus normalization mappings — not new vendor branches scattered across handlers.

## Normalization (`internal/normalize`)

- **Canonical structs** here define what downstream sees (e.g. OHLC bars, quotes). Field names and units (timestamp RFC3339 UTC, price decimals) are consistent across vendors.
- Mapping functions take **adapter output** → **normalized types**; keep them pure where possible for easy tests.

## Data and storage

- **No domain persistence** in this service: do not add a database or file store for market series, user state, or scanner grids unless architecture.md is updated first.
- **Optional in-memory cache** (if ever added) must be documented as best-effort, bounded, and non-authoritative — never required for correctness of the contract.

## Testing

- **Unit-test** normalization and adapter parsing with **fixture JSON** (small files under `testdata/` or embedded strings) — no live vendor calls in default `go test`.
- Use **integration tests** behind a build tag or CI job when hitting real or sandbox vendor APIs.

## File organization

- `contract/<vendor>/<date>/` — symbol master CSV snapshots (Dhan, Fyers); refresh via `cmd/refresh-*-contracts`.
- `internal/contracts/<vendor>/` — parsers and lookup indexes for those snapshots.
- `internal/config/` — validated configuration and secrets references.
- `internal/httpapi/` — versioned routes, middleware, HTTP handlers.
- `internal/ws/` — WebSocket hub and connection lifecycle (when used).
- `internal/gateway/` — use-case orchestration (e.g. OHLCV resolution across Fyers + Dhan contracts, then vendor calls).
- `internal/normalize/` — public contract types and vendor → gateway JSON mappers.
- `internal/adapters/<vendor>/` — vendor-only HTTP/WebSocket clients (e.g. `internal/adapters/dhan` uses package `dhancharts` for Dhan REST charts to avoid clashing with `internal/contracts/dhan`).
- `cmd/server/` — HTTP server entrypoint.
- `pkg/` — optional shared packages if multiple commands need them.
- `api/` — optional OpenAPI or schema artifacts for the public contract.
