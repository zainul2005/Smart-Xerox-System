
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
import os
import logging

import cloudinary
import cloudinary.utils

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi.responses import Response
from jose import jwt, JWTError
from pwdlib import PasswordHash

from app.database import get_connection

load_dotenv()

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])

password_hash = PasswordHash.recommended()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/login")


def create_access_token(data: dict):
    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY is missing")

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_admin(token: str = Depends(oauth2_scheme)):
    if not SECRET_KEY:
        raise HTTPException(
            status_code=500,
            detail="Server authentication configuration is missing"
        )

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
def admin_login(form_data: OAuth2PasswordRequestForm = Depends()):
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

        token = create_access_token({"sub": admin["username"]})

        return {
            "access_token": token,
            "token_type": "bearer"
        }

    finally:
        cursor.close()
        connection.close()


# VIEW ALL ORDERS
@router.get("/orders")
def get_all_orders(admin: str = Depends(get_current_admin)):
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

        if cursor.rowcount == 0:
            connection.rollback()

            raise HTTPException(
                status_code=404,
                detail="Pending order not found"
            )

        connection.commit()

        return {
            "message": f"Order {new_status.lower()} successfully",
            "order_id": order_id,
            "status": new_status
        }

    except HTTPException:
        raise

    except Exception:
        connection.rollback()
        logger.exception("ORDER STATUS UPDATE ERROR")
        raise HTTPException(
            status_code=500,
            detail="Could not update order status"
        )

    finally:
        cursor.close()
        connection.close()


# DOWNLOAD CUSTOMER DOCUMENT FROM CLOUDINARY
@router.get("/orders/{order_id}/document")
def download_document(
    order_id: str,
    admin: str = Depends(get_current_admin)
):
    connection = None
    cursor = None

    try:
        # 1. Connect to database
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # 2. Find document details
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

        # 3. Check Cloudinary configuration
        if not all([
            os.getenv("CLOUDINARY_CLOUD_NAME"),
            os.getenv("CLOUDINARY_API_KEY"),
            os.getenv("CLOUDINARY_API_SECRET")
        ]):
            raise HTTPException(
                status_code=500,
                detail="Cloudinary configuration is missing"
            )

        public_id = document["stored_filename"]
        original_filename = document["original_filename"]

        if not public_id or not original_filename:
            raise HTTPException(
                status_code=400,
                detail="Document information is incomplete"
            )

        file_format = Path(original_filename).suffix.lstrip(".").lower()

        if file_format not in {"pdf", "jpg", "jpeg", "png"}:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document format"
            )

        # 4. Generate a time-limited private download URL
        download_url = cloudinary.utils.private_download_url(
            public_id,
            file_format,
            resource_type="raw",
            type="private",
            attachment=True,
            expires_at=int(
                (
                    datetime.now(timezone.utc)
                    + timedelta(minutes=5)
                ).timestamp()
            )
        )

        # 5. Retrieve the private file from Cloudinary
        with urlopen(download_url, timeout=30) as cloudinary_response:
            file_content = cloudinary_response.read()
            content_type = cloudinary_response.headers.get_content_type()

        if not file_content:
            raise HTTPException(
                status_code=502,
                detail="Cloudinary returned an empty document"
            )

        # 6. Return file directly to the admin browser
        safe_filename = Path(original_filename).name

        logger.info(
            "DOCUMENT DOWNLOAD SUCCESSFUL | order_id=%s | public_id=%s",
            order_id,
            public_id
        )

        return Response(
            content=file_content,
            media_type=content_type,
            headers={
                "Content-Disposition": (
                    f"attachment; filename*=UTF-8''{quote(safe_filename)}"
                ),
                "Content-Length": str(len(file_content)),
                "Cache-Control": "no-store"
            }
        )

    except HTTPException:
        raise

    except (HTTPError, URLError):
        logger.exception(
            "CLOUDINARY DOCUMENT RETRIEVAL FAILED | order_id=%s",
            order_id
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve document from Cloudinary"
        )

    except Exception:
        logger.exception(
            "DOCUMENT DOWNLOAD ERROR | order_id=%s",
            order_id
        )

        raise HTTPException(
            status_code=500,
            detail="Could not download customer document"
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
