
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os

from dotenv import load_dotenv
from fastapi import (
    APIRouter, HTTPException, status, Depends
)
from fastapi.security import (
    OAuth2PasswordRequestForm, OAuth2PasswordBearer
)
from fastapi.responses import FileResponse
from jose import jwt, JWTError
from pwdlib import PasswordHash

from app.database import get_connection

load_dotenv()

router = APIRouter(prefix="/admin", tags=["Admin"])

password_hash = PasswordHash.recommended()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/admin/login"
)

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"


def create_access_token(data: dict):
    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY is missing from .env")

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_admin(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if not username:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

        return username

    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )


# ADMIN LOGIN
@router.post("/login")
def admin_login(
    form_data: OAuth2PasswordRequestForm = Depends()
):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM admins WHERE username = %s",
            (form_data.username,)
        )

        admin = cursor.fetchone()

        if not admin or not password_hash.verify(
            form_data.password,
            admin["password_hash"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Incorrect username or password"
            )

        token = create_access_token(
            {"sub": admin["username"]}
        )

        return {
            "access_token": token,
            "token_type": "bearer"
        }

    finally:
        cursor.close()
        connection.close()


# VIEW ALL ORDERS
@router.get("/orders")
def get_all_orders(
    admin: str = Depends(get_current_admin)
):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                o.id,
                o.order_id,
                o.customer_name,
                o.mobile,
                o.copies,
                o.color_mode,
                o.print_side,
                o.status,
                o.created_at,
                d.original_filename
            FROM orders o
            LEFT JOIN order_documents d
                ON o.order_id = d.order_id
            ORDER BY o.created_at DESC
        """)

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


# APPROVE OR REJECT ORDER
@router.put("/orders/{order_id}/status")
def update_order_status(
    order_id: str,
    new_status: str,
    admin: str = Depends(get_current_admin)
):
    if new_status not in {"Approved", "Rejected"}:
        raise HTTPException(
            status_code=400,
            detail="Status must be Approved or Rejected"
        )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            UPDATE orders
            SET status = %s
            WHERE order_id = %s AND status = 'Pending'
            """,
            (new_status, order_id)
        )

        connection.commit()

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Pending order not found"
            )

        return {
            "message": f"Order {new_status.lower()} successfully",
            "order_id": order_id,
            "status": new_status
        }

    finally:
        cursor.close()
        connection.close()


# DOWNLOAD CUSTOMER DOCUMENT
@router.get("/orders/{order_id}/document")
def download_document(
    order_id: str,
    admin: str = Depends(get_current_admin)
):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT original_filename, stored_filename
            FROM order_documents
            WHERE order_id = %s
            """,
            (order_id,)
        )

        document = cursor.fetchone()

        if not document:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        file_path = UPLOAD_DIR / Path(
            document["stored_filename"]
        ).name

        if not file_path.is_file():
            raise HTTPException(
                status_code=404,
                detail="Uploaded file not found"
            )

        return FileResponse(
            path=str(file_path),
            filename=document["original_filename"]
        )

    finally:
        cursor.close()
        connection.close()
