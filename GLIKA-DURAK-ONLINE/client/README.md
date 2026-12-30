# GLIKA: DURAK ONLINE — client

React + TypeScript + Vite client.

## Local two-player test

Prerequisites: Node.js 22+ and Docker Compose.

1. From `GLIKA-DURAK-ONLINE/`, start the isolated PostgreSQL database:

   ```bash
   docker compose -f docker-compose.dev.yml up -d
   ```

2. In terminal 1, start the authenticated local demo server:

   ```bash
   cd server
   npm install
   npm run dev:local
   ```

   The server listens only on `127.0.0.1:8787`, applies migrations and creates/reuses `demo-room`.

3. In terminal 2, configure and start the client:

   ```bash
   cd client
   npm install
   cp .env.example .env.local
   npm run dev
   ```

4. Open `http://127.0.0.1:5173`. The form is prefilled for player 1. Connect.
5. Open a private/incognito browser window. Edit `client/.env.local` temporarily to use `token=Bearer%20demo-player-2`, restart Vite, then connect from that second window. (Alternatively change the WebSocket URL in the form to `ws://127.0.0.1:8787/ws?token=demo-player-2`.)

Demo identities and tokens are hard-coded, localhost-only test credentials. They are not GLIKA accounts and must never be used on a public or shared server. The demo server binds to loopback and allows only the local Vite origins.

## Production build

```bash
npm run build
npm run preview
```
