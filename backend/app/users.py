from pathlib import Path

from fastapi import HTTPException
from psycopg import Error as PsycopgError
from psycopg import errors
from psycopg.rows import dict_row

from .config import RECORDINGS_DIR
from .db import db_connect
from .schemas import CreateUserRequest, SetGoldenTemplateRequest

def _initialize_users_table() -> None:
    with db_connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    uid TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
                    display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
                    sport TEXT NOT NULL CHECK (length(trim(sport)) > 0),
                    foldername TEXT GENERATED ALWAYS AS (
                        trim(both '-' from regexp_replace(
                            lower(regexp_replace(display_name, '[^a-zA-Z0-9 ]', '', 'g')),
                            '\\s+',
                            '-',
                            'g'
                        ))
                    ) STORED,
                    golden_template TEXT,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    CHECK (foldername ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$')
                );
                """
            )
            cursor.execute(
                """
                ALTER TABLE public.users
                ADD COLUMN IF NOT EXISTS golden_template TEXT;
                """
            )
            cursor.execute(
                """
                ALTER TABLE public.users
                ALTER COLUMN uid
                SET DEFAULT gen_random_uuid()::text;
                """
            )
            cursor.execute(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1
                        FROM pg_constraint
                        WHERE conname = 'users_foldername_unique'
                          AND conrelid = 'public.users'::regclass
                    ) THEN
                        ALTER TABLE public.users
                        ADD CONSTRAINT users_foldername_unique UNIQUE (foldername);
                    END IF;
                END;
                $$;
                """
            )

def _get_user_by_uid(user_uid: str) -> dict[str, str | None]:
    with db_connect() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT uid, display_name, sport, foldername, golden_template
                FROM users
                WHERE uid = %s
                """,
                (user_uid,),
            )
            user = cursor.fetchone()

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return user

def _validate_video_name(video_name: str) -> str:
    normalized_video_name = video_name.strip()
    if not normalized_video_name:
        raise HTTPException(status_code=400, detail="video_name is required")
    if "/" in normalized_video_name or "\\" in normalized_video_name:
        raise HTTPException(status_code=400, detail="Invalid video_name")
    return normalized_video_name

def list_users() -> list[dict[str, str | None]]:
    try:
        with db_connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT uid, display_name, sport, foldername, golden_template
                    FROM users
                    ORDER BY display_name ASC
                    """
                )
                users = cursor.fetchall()
    except PsycopgError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    return users

def create_user(payload: CreateUserRequest) -> dict[str, str | None]:
    display_name = payload.display_name.strip()
    sport = payload.sport.strip()

    if not display_name:
        raise HTTPException(status_code=400, detail="display_name is required")
    if not sport:
        raise HTTPException(status_code=400, detail="sport is required")

    try:
        with db_connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (display_name, sport)
                    VALUES (%s, %s)
                    RETURNING uid, display_name, sport, foldername, golden_template
                    """,
                    (display_name, sport),
                )
                user = cursor.fetchone()
    except errors.UniqueViolation as exc:
        raise HTTPException(
            status_code=409,
            detail="User uid or foldername already exists",
        ) from exc
    except PsycopgError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    if user is None:
        raise HTTPException(status_code=500, detail="Failed to create user")

    return user

def set_golden_template(
    user_uid: str, payload: SetGoldenTemplateRequest
) -> dict[str, str | None]:
    user = _get_user_by_uid(user_uid)
    video_name = payload.video_name.strip()
    if not video_name:
        raise HTTPException(status_code=400, detail="video_name is required")
    if "/" in video_name or "\\" in video_name:
        raise HTTPException(status_code=400, detail="Invalid video_name")

    file_path = RECORDINGS_DIR / user["foldername"] / video_name
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Video file not found")

    try:
        with db_connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET golden_template = %s
                    WHERE uid = %s
                    RETURNING uid, display_name, sport, foldername, golden_template
                    """,
                    (video_name, user_uid),
                )
                updated_user = cursor.fetchone()
    except PsycopgError as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc

    if updated_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return updated_user



def clear_golden_template(user_uid: str) -> None:
    try:
        with db_connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET golden_template = NULL
                    WHERE uid = %s
                    """,
                    (user_uid,),
                )
    except PsycopgError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {exc}",
        ) from exc


initialize_users_table = _initialize_users_table
get_user_by_uid = _get_user_by_uid
validate_video_name = _validate_video_name
