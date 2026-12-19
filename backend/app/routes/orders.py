
import os
import uuid
import logging
from pathlib import Path

import cloudinary
import cloudinary.uploader

from dotenv import load_dotenv
from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.database import get_connection

load_dotenv()

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["Orders"])

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def configure_cloudinary():
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
    api_key = os.getenv("CLOUDINARY_API_KEY")
    api_secret = os.getenv("CLOUDINARY_API_SECRET")

    if not all([cloud_name, api_key, api_secret]):
        raise RuntimeError("Cloudinary credentials are missing")

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True
    )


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
    uploaded_public_id = None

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

        # Read and validate document
        file_content = await document.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded document is empty"
            )

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail="Maximum document size is 10 MB"
            )

        # Configure Cloudinary
        configure_cloudinary()

        # Generate Order ID
        order_id = "SX-" + uuid.uuid4().hex[:10].upper()

        stored_filename = (
            f"smart-xerox-documents/{order_id}{extension}"
        )

        # Upload private document to Cloudinary
        upload_result = cloudinary.uploader.upload(
            file_content,
            resource_type="raw",
            type="private",
            public_id=stored_filename,
            overwrite=False
        )

        uploaded_public_id = upload_result.get("public_id")

        if not uploaded_public_id:
            raise RuntimeError(
                "Cloudinary upload did not return a public ID"
            )

        logger.warning(
            "CLOUDINARY UPLOAD VERIFIED | public_id=%s | asset_id=%s | resource_type=%s | type=%s | asset_folder=%s",
            upload_result.get("public_id"),
            upload_result.get("asset_id"),
            upload_result.get("resource_type"),
            upload_result.get("type"),
            upload_result.get("asset_folder")
        )
        # Save order in TiDB
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO orders
            (
                order_id,
                customer_name,
                mobile,
                copies,
                color_mode,
                print_side,
                status
            )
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
            (
                order_id,
                original_filename,
                stored_filename
            )
            VALUES (%s, %s, %s)
            """,
            (
                order_id,
                document.filename,
                uploaded_public_id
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
        raise

    except Exception:
        logger.exception("ORDER SUBMISSION ERROR")

        if connection:
            connection.rollback()

        if uploaded_public_id:
            try:
                cloudinary.uploader.destroy(
                    uploaded_public_id,
                    resource_type="raw",
                    type="private"
                )
            except Exception:
                logger.exception("CLOUDINARY CLEANUP ERROR")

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
