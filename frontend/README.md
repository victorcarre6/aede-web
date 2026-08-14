# Aede frontend

React and TypeScript interface for Aede. It provides Spotify search and selection, a
live download queue, one-time result saving, YouTube Music suggestions, and session
settings.

## Development

```bash
npm install
npm run dev
```

The Vite development server runs at [http://localhost:5173](http://localhost:5173) and proxies `/api` to the FastAPI backend on port `8000`.

## Checks

```bash
npm run lint
npm run build
```

The root production image builds the static application and serves it from FastAPI on
the same origin as the API and SSE stream.
