import os
import secrets
from contextlib import closing
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException
from psycopg import sql
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def require_token(authorization: str | None = Header(default=None)) -> None:
    """모든 CRUD 요청 보호: `Authorization: Bearer <CRUD_API_TOKEN>` 필요."""
    expected = os.getenv("CRUD_API_TOKEN")
    if not expected:
        # 토큰이 설정되지 않으면 열지 않는다(fail closed).
        raise HTTPException(503, "CRUD token is not configured")
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not secrets.compare_digest(
        supplied.strip().encode(), expected.encode()
    ):
        raise HTTPException(403, "Unauthorized CRUD request")


router = APIRouter(
    prefix="/api/crud", tags=["CRUD"], dependencies=[Depends(require_token)]
)


def get_connection():
    if os.getenv("CRUD_ENABLED") != "1":
        raise HTTPException(403, "CRUD is disabled")

    conn = psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode=os.environ["DB_SSLMODE"],
        connect_timeout=10,
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_user, current_schema()")
            db_user, db_schema = cur.fetchone()
        if db_user != os.environ["DB_USER"].split(".")[0]:
            raise HTTPException(403, "DB account mismatch")
        if db_schema != os.environ["DB_SCHEMA"]:
            raise HTTPException(403, "DB schema mismatch")
        return conn
    except Exception:
        conn.close()
        raise


@router.get("/health")
def crud_health():
    try:
        with closing(get_connection()):
            return {"status": "ok", "module": "crud", "database_connected": True}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Database connection failed") from None


class CrudBody(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


@router.post("", status_code=201)
def create_item(body: CrudBody):
    try:
        with closing(get_connection()) as conn:
            with conn.cursor() as cur:
                table = sql.Identifier(os.environ["DB_SCHEMA"], "crud_test")
                cur.execute(
                    sql.SQL(
                        "INSERT INTO {} (content) VALUES (%s) "
                        "RETURNING id, content, created_at"
                    ).format(table),
                    (body.content,),
                )
                row = cur.fetchone()
            conn.commit()
        return {
            "status": "success",
            "operation": "CREATE",
            "id": row[0],
            "content": row[1],
            "created_at": row[2],
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Data creation failed") from None
