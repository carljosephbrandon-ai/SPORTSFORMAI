from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from psycopg import Error as PsycopgError

from .api import api_router
from .users import initialize_users_table

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "FastAPI backend is running"}


@app.on_event("startup")
def on_startup() -> None:
    try:
        initialize_users_table()
    except PsycopgError as exc:
        raise RuntimeError(f"Failed to initialize users table: {exc}") from exc

