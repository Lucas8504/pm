import os
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, status, Cookie, Form, Response, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Config
DEFAULT_STATIC_DIR = Path(os.environ.get("STATIC_DIR", "/app/out"))

HELLO_WORLD_HTML = """<!DOCTYPE html>
<html>
    <head>
        <title>Kanban Studio - MVP</title>
        <style>
            body { font-family: sans-serif; margin: 40px; background: #f8fafc; color: #032147; }
            h1 { color: #209dd7; }
            .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }
            .form-group { margin-bottom: 1rem; }
            input { padding: 0.5rem; border: 1px solid #ccc; border-radius: 4px; }
            button { padding: 0.5rem 1rem; background: #753991; color: white; border: none; border-radius: 4px; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Iniciar sesión - Kanban Studio</h1>
            <form action="/api/login" method="POST">
                <div class="form-group">
                    <label>Usuario:</label><br>
                    <input type="text" name="username" required placeholder="usuario" />
                </div>
                <div class="form-group">
                    <label>Contraseña:</label><br>
                    <input type="password" name="password" required placeholder="contraseña" />
                </div>
                <button type="submit">Entrar</button>
            </form>
        </div>
    </body>
</html>
"""

# Credenciales simuladas (MVP)
AUTH_CREDENTIALS = {"username": "usuario", "password": "contraseña"}

# Token de sesión simple (en producción usar JWT y hash)
SESSION_TOKEN = __import__("secrets").token_urlsafe(32)


class LoginResponse(BaseModel):
    success: bool
    message: str = ""


def json_dumps(data: dict) -> str:
    return json.dumps(data)


def check_auth(request: Request) -> bool:
    """Dependency to check authentication."""
    session_token = request.cookies.get("session_token")
    return session_token == SESSION_TOKEN


def create_app(static_dir: Path = DEFAULT_STATIC_DIR) -> FastAPI:
    app = FastAPI(title="Project Management MVP", version="0.2.0")

    # API Routes
    @app.get("/api/ping")
    def ping():
        return {"status": "ok", "message": "pong"}

    @app.get("/api/session", response_class=HTMLResponse)
    def check_session(
        session_token: Optional[str] = Cookie(default=None, alias="session_token")
    ):
        if session_token == SESSION_TOKEN:
            return HTMLResponse(content=json_dumps({"authenticated": True}))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    @app.post("/api/login", response_class=HTMLResponse)
    def login(
        response: Response,
        username: str = Form(...),
        password: str = Form(...),
    ):
        if username == AUTH_CREDENTIALS["username"] and password == AUTH_CREDENTIALS["password"]:
            response.set_cookie(
                key="session_token",
                value=SESSION_TOKEN,
                httponly=True,
                secure=False,  # False for dev, True in production
                samesite="lax",
                max_age=3600,
            )
            return HTMLResponse(
                content=json_dumps({"authenticated": True}),
                headers={"HX-Refresh": "true"},
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )

    @app.post("/api/logout")
    def logout(response: Response):
        response.delete_cookie("session_token")
        return LoginResponse(success=True, message="Sesión cerrada")

    # Login page route (public)
    @app.get("/login", response_class=HTMLResponse)
    def login_page():
        return HELLO_WORLD_HTML

    # Static files mount
    if static_dir.is_dir():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

        @app.get("/", response_class=HTMLResponse)
        async def root(request: Request, authenticated: bool = Depends(check_auth)):
            if not authenticated:
                return RedirectResponse(url="/login", status_code=303)
            # Serve index.html from static dir
            index_path = static_dir / "index.html"
            if index_path.exists():
                return index_path.read_text(encoding="utf-8")
            return HTMLResponse(content=json_dumps({"error": "index.html not found"}))
    else:
        @app.get("/", response_class=HTMLResponse)
        def read_root():
            return HELLO_WORLD_HTML

    return app


app = create_app()