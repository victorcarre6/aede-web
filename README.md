# Aede Web

A stateless web interface for resolving Spotify links with spotDL and saving the
result directly to the browser. The server keeps no library, database, or settings
file. Media exists only while a job is active and is erased after its one-time
download or after `RESULT_TTL_SECONDS` (30 minutes by default).

## Deploy from GitHub on SnapDeploy

1. Push this repository to GitHub.
2. In SnapDeploy, create a container from that repository and select the branch.
3. Keep the repository root as the build root. SnapDeploy will use `Dockerfile`.
4. Select the custom Docker/Dockerfile deployment mode rather than Python or Node
   framework auto-detection.
5. Configure container port `8080` and health path `/api/health`.
6. Optionally set `THREADS` (default `4`) and `RESULT_TTL_SECONDS` (default `1800`).
7. Deploy. Future pushes to the configured branch can trigger automatic deployments.

The app intentionally has no volume and needs no database. A rolling deployment or
container restart discards active jobs, which is part of the stateless design.

## Local production test

```sh
docker compose up --build
```

Open `http://localhost:1902`.

## Development

Backend:

```sh
pip install -r backend/requirements.txt
cd backend
uvicorn main:app --reload --port 8000
```

Frontend:

```sh
cd frontend
npm ci
npm run dev
```

The Vite development proxy sends `/api` requests to the backend.
