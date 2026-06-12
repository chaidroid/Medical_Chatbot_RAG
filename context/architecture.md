# Architecture Context

## What This Backend Is

This service is an **API and WebSocket gateway** that sits between clients (frontend, other apps) and **third-party market vendors** (Dhan, Fyers, and similar). It:

- Accepts **canonical** HTTP routes and WebSocket subscriptions from downstream consumers.
- Calls the appropriate **vendor APIs** (each with its own shapes, auth, and quirks).
- **Normalizes** vendor payloads into a single, stable contract before responding or pushing events.

There is **no file storage and no application database**. The process is **stateless** for persisted domain data: responses and streams are computed per request or live session and passed straight to the frontend or other downstream applications. Any caching is optional, in-memory, and non-authoritative (not part of the core model).

## Stack

| Layer        | Technology        | Role |
| ------------ | ----------------- | ---- |
| Runtime      | Go                | HTTP server, WebSocket hub, concurrency, vendor HTTP clients |
| Ingress      | HTTP/1.1, WebSocket | Public `api/v1/...` surface; WS channels for live normalized events |
| Integrations | Vendor SDKs/REST  | Dhan, Fyers, etc. — isolated per adapter |
| Shape        | Normalization layer | Maps vendor JSON to internal DTOs, then to API contract |

## Go Folder Scaffolding

Repository layout (adjust names to match the repo root, but keep the separation of concerns):

```text
.
├── contract/                    # symbol masters by date — see feature spec 02
│   ├── fyers/<YYYYMMDD>/        # app (frontend + backend) symbol lookups — Fyers-style ids/symbols
│   ├── dhan/<YYYYMMDD>/         # building Dhan vendor API requests (security id, segment, instrument, …)
├── cmd/
│   └── server/
│       └── main.go              # entry: config load, wiring, listen
├── internal/
│   ├── config/                  # env, flags, validated settings
│   ├── httpapi/                 # router, middleware, route registration
│   ├── ws/                      # WebSocket upgrade, hub, per-connection fan-out
│   ├── gateway/                 # orchestration: pick adapter, call, normalize, return
│   ├── normalize/               # canonical types + mapping from vendor models
│   └── adapters/                # one package per vendor; only place vendor SDKs/URLs live
│       ├── dhan/                # e.g. package dhancharts for Dhan REST; WS client when added
│       ├── fyers/
│       └── ...
├── pkg/                         # optional: types shared across multiple binaries/tests
└── api/                         # optional: OpenAPI/JSON schema for the public contract
```

**Guidelines**

- **`internal/`**: all application logic that must not be imported by external modules.
- **`adapters/`**: encapsulate auth, base URLs, retries, and raw vendor responses; return vendor-specific structs or raw bytes parsed in one place.
- **`normalize/`**: the only place that defines **what the frontend sees** (OHLC bars, quotes, etc.).
- **`gateway/`**: glue only — no vendor URLs here; it delegates to `adapters` and `normalize`.

## Request Flow (Conceptual)

1. Client calls **`GET /api/v1/{instrument}/ohlc/1m`** (or connects to a WS topic derived from the same resource model).
2. **Gateway** resolves `instrument` and requested resolution (`1m`).
3. **Adapter** (e.g. Dhan) performs the vendor HTTP call (exact path/query per vendor docs).
4. **Normalize** maps the vendor response into the stable OHLC DTO list.
5. Server returns JSON (HTTP) or emits normalized frames (WebSocket) — **no persistence** of series data in this service.

## Example Route

| Public surface | Role |
| -------------- | ---- |
| `GET /api/v1/{instrument}/ohlc/1m` | One-minute OHLC series for `{instrument}` in normalized form |

**Behavior:** the gateway selects the configured vendor (e.g. Dhan), invokes that vendor’s historical or intraday OHLC API per their documentation, then maps the result to the common OHLC schema returned by this service. Vendor URL paths and query parameters live **only** in the Dhan (or other) adapter; this document does not pin their docs — wire them when integrating.

Additional routes follow the same pattern: **`/api/v1/...`** stays stable; **adapters** swap or fan-in vendors as product rules require.

## System Boundaries

| Area | Responsibility |
| ---- | ---------------- |
| `cmd/server` | Process lifetime, graceful shutdown, listening ports |
| `internal/httpapi` | Versioned REST surface, errors, tracing hooks |
| `internal/ws` | Real-time delivery of normalized events to subscribers |
| `internal/gateway` | Per-request orchestration; no vendor-specific URLs |
| `internal/normalize` | Canonical models returned to clients |
| `internal/adapters/*` | Vendor-only I/O and parsing |

## Storage Model

- **None for domain data.** No database or object store for market series, user portfolios, or scanner state in this service.
- **Secrets and config** may come from environment or a secrets manager at deploy time only — not from an app-owned datastore for OHLC or ticks.

## Auth and Access Model

- **Downstream → this gateway:** define explicitly (e.g. API key, JWT, or mTLS) as the product hardens; not delegated to vendors inside one user session without a clear mapping.
- **This gateway → vendors:** each adapter uses that vendor’s auth (API keys, OAuth, etc.) from configuration; credentials never leak into normalized payloads.

## Invariants

1. **Stateless core:** no reliance on this service to persist OHLC, quotes, or scanner grids; data flows through to the client or downstream app.
2. **Stable external contract:** path and JSON shapes under `/api/v1/` remain vendor-agnostic; vendor differences do not escape past normalization.
3. **Vendor logic is isolated:** new broker = new `internal/adapters/{name}` plus normalize mappings — not scattered handlers.
4. **Gateway handlers stay thin:** parse input, call gateway, write response or WS frame; no business rules hidden in HTTP boilerplate.
