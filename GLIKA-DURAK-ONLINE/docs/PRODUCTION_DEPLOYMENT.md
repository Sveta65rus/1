# Production deployment: durak.glika.ru

This guide deploys the existing GLIKA Durak client and the production HTTP/WebSocket host.
It does not change `glika.ru`, `api-clean.glika.ru`, or any other Nginx virtual host.

## Runtime layout

- Browser client: `https://durak.glika.ru`
- Same-origin API: `https://durak.glika.ru/auth/guest` and `/lobby/*`
- Same-origin WebSocket: `wss://durak.glika.ru/ws`
- Node server: `127.0.0.1:8787` (not exposed publicly)
- PostgreSQL database: `glika_durak`

The client derives the WebSocket URL from the current page origin by default. Keep the API on the same origin to avoid browser CORS configuration.

## Build and run the server

Deploy the repository branch `feature/durak-engine-completion`. Do not deploy the local-only `server/src/dev-server.ts`; production uses `server/src/production-server.ts`.

Install Node.js 22+ and PostgreSQL 16+, create a dedicated database/user, then configure a root-readable environment file at `/etc/glika-durak.env`:

```dotenv
DATABASE_URL=postgresql://durak_user:CHANGE_ME@127.0.0.1:5432/glika_durak
DURAK_GUEST_TOKEN_SECRET=GENERATE_A_RANDOM_SECRET_AT_LEAST_32_CHARACTERS
DURAK_HOST=127.0.0.1
DURAK_PORT=8787
DURAK_TURN_TIMEOUT_MS=60000
DURAK_ALLOWED_ORIGINS=https://durak.glika.ru
```

Generate the guest secret on the VPS with `openssl rand -hex 32`. Never commit the real environment file or secret.

From `GLIKA-DURAK-ONLINE/server`:

```bash
npm ci
npm run build
npm start
```

The server applies ordered PostgreSQL migrations at startup. Verify locally on the VPS:

```bash
curl -fsS http://127.0.0.1:8787/health
```

Run it under systemd in production with `WorkingDirectory` set to the server directory and `EnvironmentFile=/etc/glika-durak.env`. Restart policy should be `on-failure`; run as a dedicated unprivileged service account.

## Nginx additions

Add the following locations **inside the existing HTTPS server block for durak.glika.ru only**. Preserve its current TLS settings and static SPA location. Do not edit the `glika.ru` or `api-clean.glika.ru` server blocks.

```nginx
location = /auth/guest {
    proxy_pass http://127.0.0.1:8787/auth/guest;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location ^~ /lobby/ {
    proxy_pass http://127.0.0.1:8787;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header Origin $http_origin;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}

location = /ws {
    access_log off;
    proxy_pass http://127.0.0.1:8787/ws;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header Origin $http_origin;
    proxy_read_timeout 75s;
    proxy_send_timeout 75s;
    proxy_buffering off;
}
```

Disabling the access log for `/ws` is intentional: the short-lived guest token is sent in the WebSocket query string, so it must not be written to ordinary access logs.

Validate and reload only after the Durak locations are added:

```bash
nginx -t && systemctl reload nginx
```

## Acceptance checks

1. `curl -fsS https://durak.glika.ru/health` returns the Durak health JSON.
2. Open `https://durak.glika.ru`; guest session initialization succeeds.
3. Create a public 2-player table in one browser.
4. Open the public lobby in a second browser and join the listed open table; the server starts the game when the table fills.
5. Both browsers receive private player views and can make legal moves.
6. Restart the service and verify the active match is restored from PostgreSQL.

The public guest flow is intended for the initial open throw-in mode. Tables are discoverable in the open lobby and joined by their room ID; there are no private rooms or join codes. Do not expose transfer/Chinese modes or claim GLIKA VPN entitlement until a trusted VPN entitlement adapter is connected.
