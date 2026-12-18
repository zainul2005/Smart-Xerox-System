
import uuid
import shutil
import logging
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.database import get_connection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["Orders"])

UPLOAD_DIR = Path("app/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


@router.post("/create")
async def create_order(
    customer_name: str = Form(...),
    mobile: str = Form(...),
    copies: int = Form(...),
    color_mode: str = Form(...),
    print_side: str = Form(...),
    document: UploadFile = File(...)
):
    connection = None
    cursor = None
    saved_path = None

    try:
        extension = Path(document.filename or "").suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Only PDF, JPG and PNG files are allowed"
            )

        if copies < 1 or copies > 500:
            raise HTTPException(
                status_code=400,
                detail="Copies must be between 1 and 500"
            )

        if color_mode not in {"Black & White", "Colour"}:
            raise HTTPException(
                status_code=400,
                detail="Invalid color mode"
            )

        if print_side not in {"Single Side", "Double Side"}:
            raise HTTPException(
                status_code=400,
                detail="Invalid print side"
            )

        order_id = "SX-" + uuid.uuid4().hex[:10].upper()

        stored_filename = f"{order_id}{extension}"
        saved_path = UPLOAD_DIR / stored_filename

        with saved_path.open("wb") as buffer:
            shutil.copyfileobj(document.file, buffer)

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO orders
            (order_id, customer_name, mobile, copies,
             color_mode, print_side, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'Pending')
            """,
            (
                order_id,
                customer_name,
                mobile,
                copies,
                color_mode,
                print_side
            )
        )

        cursor.execute(
            """
            INSERT INTO order_documents
            (order_id, original_filename, stored_filename)
            VALUES (%s, %s, %s)
            """,
            (
                order_id,
                document.filename,
                stored_filename
            )
        )

        connection.commit()

        logger.info("Order submitted successfully: %s", order_id)

        return {
            "message": "Order submitted successfully",
            "order_id": order_id,
            "status": "Pending"
        }

    except HTTPException:
        if connection:
            connection.rollback()

        if saved_path and saved_path.exists():
            saved_path.unlink()

        raise

    except Exception:
        logger.exception("ORDER SUBMISSION ERROR")

        if connection:
            connection.rollback()

        if saved_path and saved_path.exists():
            saved_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Order submission failed"
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

        await document.close()
