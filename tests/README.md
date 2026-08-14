# tests

## Backend (`tests/backend/`)

Unit tests for the spotdl-free modules — they run **without** spotdl or ffmpeg installed.
`conftest.py` puts `backend/` on the path.

```bash
pip install pytest
pytest tests/backend -q
```

- `test_config.py` — settings validation/clamping and temporary downloader paths.
- `test_ephemeral_results.py` — one-time result consumption and file cleanup.
- `test_media.py` — response MIME types.
- `test_recommendations.py` — normalization, fallback behavior, and caching for
  YouTube Music recommendations without importing spotDL.

## Frontend

The `src/lib/` layer is pure and unit-testable (e.g. `downloads.ts` queue reducer,
`format.ts`). A `vitest` setup is not currently installed. For now the frontend is
validated by strict `tsc -b` + `vite build`:

```bash
cd frontend && npm run lint && npm run build
```

## Live / integration

A real end-to-end download requires ffmpeg and network access. Validate resolve,
download, one-time browser delivery, cleanup, and recommendations on the deployment host.
