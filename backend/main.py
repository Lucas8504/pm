import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

# In production (Docker), STATIC_DIR should be an absolute path like /app/out
# In development, it defaults to the compiled frontend output
DEFAULT_STATIC_DIR = Path(os.environ.get("STATIC_DIR", "/app/out"))

HELLO_WORLD_HTML = """
<!DOCTYPE html>
<html>
    <head>
        <title>Kanban Studio - MVP</title>
        <style>
            body { font-family: sans-serif; margin: 40px; background: #f8fafc; color: #032147; }
            h1 { color: #209dd7; }
            .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Hola Mundo - Kanban Studio Backend</h1>
            <p>El backend de FastAPI está funcionando correctamente.</p>
            <p>Compila el frontend con <code>npm run build</code> para servir la aplicación.</p>
            <p><a href="/api/ping">Probar API /api/ping</a></p>
        </div>
    </body>
</html>
"""


def create_app(static_dir: Path = DEFAULT_STATIC_DIR) -> FastAPI:
    app = FastAPI(title="Project Management MVP", version="0.1.0")

    @app.get("/api/ping")
    def ping():
        return {"status": "ok", "message": "pong"}

    if static_dir.is_dir():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    else:

        @app.get("/", response_class=HTMLResponse)
        def read_root():
            return HELLO_WORLD_HTML

    return app


app = create_app()
