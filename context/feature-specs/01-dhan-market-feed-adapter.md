# 01 — Dhan market feed adapter

Read `AGENTS.md` before starting.

Sibling spec: **[01-01 — Intraday OHLCV](01/01-01-intraday-ohlcv.md)** (REST `GET /api/v1/.../ohlcv/...` via Dhan charts intraday — separate from this WebSocket feed).

Implement **`internal/adapters/dhan`** support for DhanHQ **Live Market Feed** (WebSocket v2) so the gateway can subscribe to instruments and receive live ticks/quotes/full packets for normalization downstream.

## References (official)

- [Authentication](https://dhanhq.co/docs/v2/authentication/) — API key + secret OAuth → `accessToken`; `RenewToken`; `access-token` header on `api.dhan.co`
- [Live Market Feed](https://dhanhq.co/docs/v2/live-market-feed/) — `wss://api-feed.dhan.co?version=2&token=...&clientId=...&authType=2`
- [Instrument List](https://dhanhq.co/docs/v2/instruments/) — Security IDs for subscription payloads
- Optional: [Market Quote (REST)](https://dhanhq.co/docs/v2/market-quote/) if you need REST parity alongside WS

## Access token file (shared by all Dhan callers)

**Why `builds/`:** Keep **`dhan.access.token.json`** next to the built binaries (`server.exe`, `dhan-auth.exe`, …) under **`builds/`**, so every executable in that directory uses one token without duplicating paths.

**Canonical path:** **`<moduleRoot>/builds/dhan.access.token.json`**  
Example: `C:\Users\PC\Desktop\c\Foundry\builds\dhan.access.token.json`

**Legacy read:** If that file is missing but **`dhan.access.token.json`** still exists at **`<moduleRoot>/`** (older layout), **`EnsureAccessToken`** still reads it. Any **renew** or **consume** **writes** the canonical **`builds/`** file (and creates **`builds/`** if needed).

Persisted shape (matches Dhan consume / renew responses):

```json
{
  "accessToken": "eyJ...",
  "expiryTime": "2026-01-01T00:00:00.000",
  "dhanClientId": "1000000001"
}
```

### Rules

1. **If there is no usable JWT** (missing file, expired with skew), the runtime **cannot** mint a token from API key/secret alone: Dhan needs a one-time **browser consent** → **`tokenId`**, then **consume** with **`app_id` / `app_secret`** (your **`DHAN_API_KEY`** / **`DHAN_API_SECRET`**). Use **`cmd/dhan-auth`** or **`DHAN_OAUTH_TOKEN_ID`** so **`EnsureAccessToken`** can **consume** and write **`builds/dhan.access.token.json`** ([Authentication](https://dhanhq.co/docs/v2/authentication/)).
2. **`DHAN_CLIENT_ID`** in **`vendorkeys.ini`** is required for **generate-consent**; after **consume**, **`dhanClientId`** is stored in the JSON and used for **RenewToken** headers.
3. **While the token is valid** but within **~30 minutes of `expiryTime`**, call **`RenewToken`** and **rewrite** the same **`builds/`** file.
4. If **RenewToken** fails or the token is hard-expired, repeat consent + consume (or **`DHAN_OAUTH_TOKEN_ID`** once per fresh consent).

**Override:** **`DHAN_ACCESS_TOKEN`** (optional **`DHAN_CLIENT_ID`**) skips the file machinery. Never log tokens.

### `vendorkeys.ini` (module root)

| Key | Role |
| --- | ---- |
| `DHAN_CLIENT_ID` | User client id (generate-consent) |
| `DHAN_API_KEY` | Dhan app id (`app_id` header) |
| `DHAN_API_SECRET` | Dhan app secret (`app_secret` header) |

Commit **`vendorkeys.example.ini`** only; keep **`vendorkeys.ini`** and token JSON out of git (see **`.gitignore`** — **`builds/`** is ignored as a whole).

### OAuth helper: `cmd/dhan-auth`

**CWD:** Walk up from **current working directory** to **`go.mod`**. Running **`.\builds\dhan-auth.exe`** from **`Foundry\builds`** works.

**Build** (module root):

```bash
go build -o builds/dhan-auth.exe ./cmd/dhan-auth
```

**Default (recommended):** one step — local HTTP listener + browser + **consume** → writes **`builds/dhan.access.token.json`**.

```bash
go run ./cmd/dhan-auth
# or:  .\builds\dhan-auth.exe
```

1. Tool listens on **`http://127.0.0.1:5050`** (fixed; must match the **redirect URL** in your Dhan app dashboard).
2. It calls **generate-consent** and opens the login URL in the **default browser** (Windows / macOS / Linux).
3. After you sign in, Dhan redirects to **`http://127.0.0.1:5050/?tokenId=`**…; the tool captures **`tokenId`**, runs **consume**, and saves the token file.

Flag: **`-timeout`** only (default **15m**), e.g. `.\dhan-auth.exe -timeout 10m` or `.\dhan-auth.exe login -timeout 10m`.

**Manual / CI:** **`consent`** (URL only) and **`consume --token-id=...`** remain available. Or set **`DHAN_OAUTH_TOKEN_ID`** and start **`cmd/server`** so **`EnsureAccessToken`** runs **consume** without a local listener.

## Configuration (implementation)

- **`internal/dhanauth`** — **`TokenPath`**, legacy read, **`EnsureAccessToken`**, OAuth + renew, **`OAuthListener`** (loopback redirect capture).
- **`internal/vendorkeys`** — **`vendorkeys.ini`**
- **`internal/config`** — env override or **`EnsureAccessToken`**
- **Adapters** use the resolved JWT only, not API secret on each request.

## Scope (this feature)

- WebSocket **client** (v2 query params), **ping** handling, **subscribe** payloads, **receive** / decode minimal packet types.
- Go-facing API for **`internal/gateway`** / **`internal/normalize`**; no raw vendor payloads on the public HTTP contract here.
- Same **`builds/dhan.access.token.json`** contract as **`cmd/server`** / **`dhancharts`**.

## Out of scope (defer)

- Full browser proxy of the market feed; normalized tick schema + frontend WS (separate features).

## Implementation checklist

- [x] `internal/dhanauth` — **`builds/dhan.access.token.json`**, legacy read, renew + OAuth consume; **`SaveAccessTokenFile`** creates **`builds/`**
- [x] `internal/vendorkeys` — **`DHAN_CLIENT_ID`**, API key, secret
- [x] `internal/config.Load` — env or **`EnsureAccessToken`**
- [x] `cmd/dhan-auth` — default run = loopback **`OAuthListener`** + consent + consume; **`go build -o builds/dhan-auth.exe ./cmd/dhan-auth`**
- [ ] `internal/adapters/dhan` WebSocket connect, subscribe, read loop, graceful close
- [ ] Keep-alive per Dhan docs
- [ ] Unit tests with mocked WS / fixtures (no live token in default tests)

## Check when done

- Feed connects using token from file or env in a manual test
- At least one subscription works for a known `ExchangeSegment` + `SecurityId`
- No secrets or JWTs in logs or client-visible errors
