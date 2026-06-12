# 05 — CORS (browser gateway)

Filename keeps “http2” for history; **`cmd/server` today uses plain HTTP/1.1** on `ListenAndServe` only (no h2c wrapper, no `golang.org/x/net/http2` in the binary). HTTP/2 for browsers remains a **TLS / reverse-proxy** concern when you add it later.

## CORS (browser → gateway)

Foundry is often called from a **different origin** (e.g. a dev server on `http://localhost:3050`, gateway at `http://localhost:8080`). Browsers enforce CORS; without headers, `fetch` is blocked unless you proxy through the frontend dev server.

### Configuration

| Source | Meaning |
| ------ | ------- |
| Env `CORS_ALLOWED_ORIGINS` | Comma-separated **exact** `Origin` values (`scheme://host:port`). If **non-empty**, this wins over the file below. Example (apps on **3050, 3051, 3052**): `http://localhost:3050,http://localhost:3051,http://localhost:3052,http://127.0.0.1:3050,http://127.0.0.1:3051,http://127.0.0.1:3052`. |
| Module-root **`config.ini`** | Optional `KEY=value` lines ( `#` comments, blank lines ignored). Set **`CORS_ALLOWED_ORIGINS=`** to the same comma-separated list. Used **only when** the env var is unset or empty. Copy from **`config.example.ini`**. File is **gitignored** so each machine keeps its own list. |
| Same **`config.ini`**: **`TEST_URL=`** | **Not read by `cmd/server`.** Used by **`scripts/smoke/`** when **`TEST_URL`** and **`BASE_URL`** env vars are unset (see **`scripts/smoke/lib/smoke-common.sh`** / **`smoke-common.ps1`**). |

**Unset env and missing / empty `config.ini` key:** no CORS headers (default; safe for production server-to-server).

### Behaviour

- `Access-Control-Allow-Origin` is set **only** when the request’s `Origin` header **exactly** matches an allowlist entry (no `*`, no substring match).
- `Access-Control-Allow-Methods`: `GET, OPTIONS` (matches current read-only API surface).
- `Access-Control-Allow-Headers`: `Accept`, `Accept-Language`, `Authorization`, `Content-Type`, `Origin`, `X-Requested-With`.
- **No** `Access-Control-Allow-Credentials` (simple cross-origin GET without cookies).
- **Preflight:** `OPTIONS` with an allowed `Origin` returns **204 No Content** with the CORS headers (no need to register every path on the mux for OPTIONS).

Implementation: `internal/httpcors`.

### Frontend devs (Next.js, etc.)

Set the gateway env when running `cmd/server`, for example:

**Windows (PowerShell)**

```powershell
$env:CORS_ALLOWED_ORIGINS="http://localhost:3050,http://localhost:3051,http://localhost:3052,http://127.0.0.1:3050,http://127.0.0.1:3051,http://127.0.0.1:3052"
```

**cmd.exe**

```bat
set CORS_ALLOWED_ORIGINS=http://localhost:3050,http://localhost:3051,http://localhost:3052,http://127.0.0.1:3050,http://127.0.0.1:3051,http://127.0.0.1:3052
```

Then call the API from the browser at one of those origins without a same-origin proxy.

---

## HTTP/2 (not in `cmd/server` today)

- **`ListenAndServe`:** **HTTP/1.1** only (current Foundry default).
- **Future:** `ListenAndServeTLS` or a reverse proxy can add **HTTP/2 over TLS (h2)** without changing route handlers.

---

## Handler order

Incoming connection → **`httplog.AccessDump`** (appends one line per request to **`server.client.log`** only; no per-request `req-*.log` dumps) → **`httpcors.Middleware`** → **`ServeMux`**. Non-2xx responses from Dhan/XTS upstreams append a line to **`server.vendor.log`** (see `httplog.AppendVendorHTTPError`).

Process stderr + **`server.log`**: standard library logger via `cmd/server` (`attachServerLogging`).

---

## Checklist

- [x] `CORS_ALLOWED_ORIGINS` (env and optional module-root `config.ini`) + `internal/httpcors` + tests.
- [x] Plain HTTP/1.1 listener (no h2c in-tree).
- [x] Config / spec documentation.
