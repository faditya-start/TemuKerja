"""Entry FastAPI — dijalankan sebagai Vercel Python Function (PRD §11, §15).

Lokal: `uvicorn api.index:app --reload --port 8000`.
Semua rute berprefiks /api agar path asli tetap terbaca setelah rewrite Vercel.
"""

from fastapi import FastAPI

from ir import __version__

app = FastAPI(
    title="TemuKerja API",
    version=__version__,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)


@app.get("/api/health")
def health() -> dict[str, object]:
    """Status layanan. `index_loaded` menjadi True setelah M3 (indeks)."""
    return {"status": "ok", "version": __version__, "index_loaded": False}
