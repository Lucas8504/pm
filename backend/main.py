import json
import os
import secrets
from pathlib import Path
from typing import List, Optional

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    Form,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ai_service import AiOutputError, apply_board_update, run_ai_chat
from database import (
    DEFAULT_DB_PATH,
    card_belongs_to_board,
    column_belongs_to_board,
    create_card,
    delete_card,
    get_board_data,
    get_card,
    get_column,
    get_or_create_board,
    get_user_by_username,
    init_db,
    move_card,
    rename_column,
    update_card,
)

from openrouter import (
    ChatMessage,
    OpenRouterError,
    get_openrouter_client,
)

# Config
DEFAULT_STATIC_DIR = Path(os.environ.get("STATIC_DIR", "/app/out"))

LOGIN_PAGE_HTML = """<!DOCTYPE html>
<html lang="es">
    <head>
        <meta charset="utf-8" />
        <title>Kanban Studio - Iniciar sesión</title>
        <style>
            * { box-sizing: border-box; }
            body {
                margin: 0;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
                color: #032147;
                background:
                    radial-gradient(circle at 12% 18%, rgba(32, 157, 215, 0.45) 0%, transparent 42%),
                    radial-gradient(circle at 88% 82%, rgba(117, 57, 145, 0.50) 0%, transparent 46%),
                    radial-gradient(circle at 80% 12%, rgba(236, 173, 10, 0.18) 0%, transparent 38%),
                    linear-gradient(135deg, #032147 0%, #0b3d68 55%, #2c1b52 100%);
            }
            .card {
                width: 100%;
                max-width: 400px;
                background: rgba(255, 255, 255, 0.97);
                border: 1px solid rgba(236, 173, 10, 0.45);
                border-radius: 24px;
                padding: 44px 40px;
                box-shadow: 0 30px 60px rgba(3, 33, 71, 0.45);
                text-align: center;
            }
            .accent {
                width: 56px;
                height: 6px;
                background: #ecad0a;
                border-radius: 999px;
                margin: 0 auto 18px;
            }
            h1 { margin: 0 0 6px; font-size: 26px; color: #032147; }
            .subtitle { margin: 0 0 28px; font-size: 14px; color: #888888; }
            .form-group { margin-bottom: 18px; text-align: left; }
            label {
                display: block;
                font-size: 12px;
                font-weight: 600;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                color: #888888;
                margin-bottom: 6px;
            }
            input {
                width: 100%;
                padding: 12px 14px;
                font-size: 15px;
                border: 1px solid #d9e2ec;
                border-radius: 12px;
                outline: none;
                transition: border-color 150ms ease, box-shadow 150ms ease;
            }
            input:focus {
                border-color: #209dd7;
                box-shadow: 0 0 0 3px rgba(32, 157, 215, 0.18);
            }
            button {
                width: 100%;
                margin-top: 8px;
                padding: 13px 16px;
                font-size: 15px;
                font-weight: 600;
                color: #ffffff;
                background: #753991;
                border: none;
                border-radius: 999px;
                cursor: pointer;
                transition: filter 150ms ease, transform 150ms ease;
            }
            button:hover { filter: brightness(1.12); }
            button:active { transform: translateY(1px); }
            .hint { margin-top: 20px; font-size: 12px; color: #888888; }
            .error {
                margin: 0 0 16px;
                padding: 10px 12px;
                font-size: 13px;
                color: #8a1c1c;
                background: #fdecec;
                border: 1px solid #f5b5b5;
                border-radius: 10px;
            }
        </style>
    </head>
    <body>
        <main class="card">
            <div class="accent"></div>
            <h1>Kanban Studio</h1>
            <p class="subtitle">Inicia sesión para ver tu tablero</p>
            __ERROR_BLOCK__
            <form action="/api/login" method="POST">
                <div class="form-group">
                    <label for="username">Usuario</label>
                    <input id="username" type="text" name="username" required placeholder="usuario" autocomplete="username" />
                </div>
                <div class="form-group">
                    <label for="password">Contraseña</label>
                    <input id="password" type="password" name="password" required placeholder="contraseña" autocomplete="current-password" />
                </div>
                <button type="submit">Entrar</button>
            </form>
            <p class="hint">MVP: usuario "usuario" / contraseña "contraseña"</p>
        </main>
    </body>
</html>
"""

HELLO_WORLD_HTML = """<!DOCTYPE html>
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

# Credenciales simuladas (MVP)
AUTH_CREDENTIALS = {"username": "usuario", "password": "contraseña"}

# Token de sesión simple (en producción usar JWT y hash)
SESSION_TOKEN = secrets.token_urlsafe(32)


class LoginResponse(BaseModel):
    success: bool
    message: str = ""


class CardCreate(BaseModel):
    column_id: int
    title: str
    details: str = ""


class CardUpdate(BaseModel):
    title: Optional[str] = None
    details: Optional[str] = None


class CardMove(BaseModel):
    to_column_id: int
    to_index: int


class ColumnRename(BaseModel):
    title: str


class AiChatRequest(BaseModel):
    question: str
    history: List[ChatMessage] = []


def json_dumps(data: dict) -> str:
    return json.dumps(data)


def check_auth(request: Request) -> bool:
    """Dependency to check authentication."""
    return request.cookies.get("session_token") == SESSION_TOKEN


def create_app(
    static_dir: Path = DEFAULT_STATIC_DIR, db_path: Path = DEFAULT_DB_PATH
) -> FastAPI:
    app = FastAPI(title="Project Management MVP", version="0.3.0")
    conn = init_db(db_path)

    def require_auth(request: Request):
        """Dependency that returns the authenticated user or raises 401."""
        if request.cookies.get("session_token") != SESSION_TOKEN:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
            )
        user = get_user_by_username(conn, AUTH_CREDENTIALS["username"])
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
            )
        return user

    # API Routes
    @app.get("/api/ping")
    def ping():
        return {"status": "ok", "message": "pong"}

    @app.get("/api/session")
    def check_session(
        session_token: Optional[str] = Cookie(default=None, alias="session_token")
    ):
        if session_token == SESSION_TOKEN:
            return {"authenticated": True}
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    @app.post("/api/login")
    def login(username: str = Form(...), password: str = Form(...)):
        if username == AUTH_CREDENTIALS["username"] and password == AUTH_CREDENTIALS["password"]:
            redirect = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
            redirect.set_cookie(
                key="session_token",
                value=SESSION_TOKEN,
                httponly=True,
                secure=False,  # False for dev, True in production
                samesite="lax",
                max_age=3600,
            )
            return redirect
        return RedirectResponse(url="/login?error=1", status_code=status.HTTP_303_SEE_OTHER)

    @app.post("/api/logout")
    def logout(response: Response):
        response.delete_cookie("session_token")
        return LoginResponse(success=True, message="Sesión cerrada")

    # Board API (all require authentication)
    @app.get("/api/board")
    def read_board(user=Depends(require_auth)):
        board_id = get_or_create_board(conn, user["id"])
        return get_board_data(conn, board_id)

    @app.post("/api/cards", status_code=status.HTTP_201_CREATED)
    def add_card(payload: CardCreate, user=Depends(require_auth)):
        board_id = get_or_create_board(conn, user["id"])
        column = get_column(conn, payload.column_id)
        if column is None or column["board_id"] != board_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Column not found"
            )
        card_id = create_card(conn, payload.column_id, payload.title, payload.details)
        card = get_card(conn, card_id)
        return {
            "id": str(card["id"]),
            "title": card["title"],
            "details": card["details"],
        }

    @app.patch("/api/cards/{card_id}")
    def edit_card(card_id: int, payload: CardUpdate, user=Depends(require_auth)):
        board_id = get_or_create_board(conn, user["id"])
        if not card_belongs_to_board(conn, card_id, board_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Card not found"
            )
        update_card(conn, card_id, payload.title, payload.details)
        card = get_card(conn, card_id)
        return {
            "id": str(card["id"]),
            "title": card["title"],
            "details": card["details"],
        }

    @app.delete("/api/cards/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_card(card_id: int, user=Depends(require_auth)):
        board_id = get_or_create_board(conn, user["id"])
        if not card_belongs_to_board(conn, card_id, board_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Card not found"
            )
        delete_card(conn, card_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @app.post("/api/cards/{card_id}/move")
    def move(card_id: int, payload: CardMove, user=Depends(require_auth)):
        board_id = get_or_create_board(conn, user["id"])
        if not card_belongs_to_board(conn, card_id, board_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Card not found"
            )
        if not column_belongs_to_board(conn, payload.to_column_id, board_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Column not found"
            )
        try:
            move_card(conn, card_id, payload.to_column_id, payload.to_index)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="to_index must be >= 0",
            )
        return get_board_data(conn, board_id)

    @app.patch("/api/columns/{column_id}")
    def rename(column_id: int, payload: ColumnRename, user=Depends(require_auth)):
        board_id = get_or_create_board(conn, user["id"])
        if not column_belongs_to_board(conn, column_id, board_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Column not found"
            )
        rename_column(conn, column_id, payload.title)
        return {"id": str(column_id), "title": payload.title}

    # AI API (require authentication)
    @app.get("/api/ai/test")
    async def ai_test(user=Depends(require_auth)):
        """Test OpenRouter connectivity with a simple '2+2' query."""
        client = get_openrouter_client()
        try:
            response = await client.simple_query("What is 2+2? Answer with just the number.")
            return {
                "success": True,
                "query": "2+2",
                "response": response.strip(),
                "model": client.config.model,
            }
        except OpenRouterError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"OpenRouter error: {str(e)}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Unexpected error: {str(e)}",
            )

    @app.post("/api/ai/chat")
    async def ai_chat(payload: AiChatRequest, user=Depends(require_auth)):
        """Chat with the AI about the board; applies structured board updates."""
        board_id = get_or_create_board(conn, user["id"])
        board_data = get_board_data(conn, board_id)
        try:
            output = await run_ai_chat(board_data, payload.question, payload.history)
        except AiOutputError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI response error: {str(e)}",
            )
        except OpenRouterError as e:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"OpenRouter error: {str(e)}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Unexpected error: {str(e)}",
            )

        applied = {
            "created": 0,
            "updated": 0,
            "moved": 0,
            "deleted": 0,
            "renamed": 0,
            "skipped": 0,
        }
        if output.board_update is not None:
            applied = apply_board_update(conn, board_id, output.board_update)

        return {
            "reply": output.reply,
            "applied": applied,
            "board": get_board_data(conn, board_id),
        }

    # Login page (public)
    @app.get("/login", response_class=HTMLResponse)
    def login_page(error: Optional[str] = None, lang: str = "es"):
        # Normalize language
        if lang not in ("es", "en"):
            lang = "es"
        
        if lang == "en":
            error_text = "Invalid credentials. Please try again."
            title = "Sign in - Kanban Studio"
            subtitle = "Sign in to view your board"
            username_label = "Username"
            password_label = "Password"
            username_placeholder = "username"
            password_placeholder = "password"
            enter_text = "Sign in"
            hint_text = 'MVP: username "usuario" / password "contraseña"'
        else:
            error_text = "Credenciales inválidas. Inténtalo de nuevo."
            title = "Kanban Studio - Iniciar sesión"
            subtitle = "Inicia sesión para ver tu tablero"
            username_label = "Usuario"
            password_label = "Contraseña"
            username_placeholder = "usuario"
            password_placeholder = "contraseña"
            enter_text = "Entrar"
            hint_text = 'MVP: usuario "usuario" / contraseña "contraseña"'
        
        error_block = (
            f'<p class="error">{error_text}</p>'
            if error
            else ""
        )
        
        html = LOGIN_PAGE_HTML.replace("__ERROR_BLOCK__", error_block)
        html = html.replace("Kanban Studio - Iniciar sesión", title)
        html = html.replace("Inicia sesión para ver tu tablero", subtitle)
        html = html.replace("Usuario", username_label)
        html = html.replace("Contraseña", password_label)
        html = html.replace('placeholder="usuario"', f'placeholder="{username_placeholder}"')
        html = html.replace('placeholder="contraseña"', f'placeholder="{password_placeholder}"')
        html = html.replace("Entrar", enter_text)
        html = html.replace('MVP: usuario "usuario" / contraseña "contraseña"', hint_text)
        
        return HTMLResponse(content=html.replace('lang="es"', f'lang="{lang}"'))

    # Static files mount
    if static_dir.is_dir():
        # Root route with auth check, registered before the catch-all mount.
        @app.get("/", response_class=HTMLResponse)
        async def root(authenticated: bool = Depends(check_auth)):
            if not authenticated:
                return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
            index_path = static_dir / "index.html"
            if index_path.exists():
                return HTMLResponse(content=index_path.read_text(encoding="utf-8"))
            return HTMLResponse(
                content=json_dumps({"error": "index.html not found"}),
                status_code=status.HTTP_404_NOT_FOUND,
            )

        # Catch-all mount serves index.html and every static asset (/_next/...).
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    else:

        @app.get("/", response_class=HTMLResponse)
        def read_root():
            return HELLO_WORLD_HTML

    return app


app = create_app()
