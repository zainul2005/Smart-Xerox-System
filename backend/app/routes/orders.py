
import os
import uuid
import logging
import pymupdf
from pathlib import Path
from io import BytesIO

import pymupdf
from PIL import Image

import cloudinary
import cloudinary.uploader

from dotenv import load_dotenv
from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.database import get_connection

load_dotenv()

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["Orders"])

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE = 10 * 1024 * 1024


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


# --------------------------------------------------
# BLANK PAGE DETECTION
# --------------------------------------------------

def page_has_information(image):
    grayscale = image.convert("L")
    histogram = grayscale.histogram()

    dark_pixels = sum(histogram[:246])

    total_pixels = grayscale.width * grayscale.height

    minimum_pixels = max(
        30,
        int(total_pixels * 0.0001)
    )

    return dark_pixels > minimum_pixels


def analyze_document(file_content, extension):
    information_pages = 0
    blank_pages = 0
    total_pages = 0

    try:
        if extension == ".pdf":

            pdf = pymupdf.open(
                stream=file_content,
                filetype="pdf"
            )

            if pdf.is_encrypted:
                pdf.close()
                raise ValueError(
                    "Password-protected PDFs are not supported"
                )

            total_pages = len(pdf)

            if total_pages == 0:
                pdf.close()
                raise ValueError("PDF contains no pages")

            for page in pdf:

                pixmap = page.get_pixmap(
                    matrix=pymupdf.Matrix(1.5, 1.5),
                    colorspace=pymupdf.csGRAY,
                    alpha=False
                )

                image = Image.frombytes(
                    "L",
                    (pixmap.width, pixmap.height),
                    pixmap.samples
                )

                if page_has_information(image):
                    information_pages += 1
                else:
                    blank_pages += 1

            pdf.close()

        else:
            image = Image.open(BytesIO(file_content))
            image.verify()

            image = Image.open(BytesIO(file_content))

            total_pages = 1

            if page_has_information(image):
                information_pages = 1
            else:
                blank_pages = 1

        return {
            "total_pages": total_pages,
            "information_pages": information_pages,
            "blank_pages": blank_pages
        }

    except Exception as error:
        logger.exception("DOCUMENT ANALYSIS ERROR")
        raise ValueError(
            f"Unable to analyse document: {error}"
        )


# --------------------------------------------------
# PRICE CALCULATION
# --------------------------------------------------

def calculate_printing_price(
    information_pages,
    copies,
    color_mode,
    print_side
):
    if information_pages <= 0:
        raise ValueError(
            "Document contains no printable information"
        )

    if copies < 1 or copies > 500:
        raise ValueError(
            "Copies must be between 1 and 500"
        )

    if color_mode not in {"Black & White", "Colour"}:
        raise ValueError("Invalid color mode")

    if print_side not in {"Single Side", "Double Side"}:
        raise ValueError("Invalid print side")

    # Single-side printing
    if print_side == "Single Side":

        if color_mode == "Black & White":

            if information_pages <= 4:
                price_per_copy = 10
            else:
                price_per_copy = information_pages * 2

            # Minimum B&W charge per copy
            price_per_copy = max(10, price_per_copy)

        else:

            if information_pages == 1:
                price_per_copy = 10
            elif information_pages == 2:
                price_per_copy = 15
            elif information_pages in {3, 4}:
                price_per_copy = 20
            else:
                price_per_copy = information_pages * 5

    # Front-and-back printing
    else:

        sheets = (information_pages + 1) // 2

        if color_mode == "Black & White":
            price_per_copy = sheets * 3
            price_per_copy = max(10, price_per_copy)

        else:
            price_per_copy = sheets * 10

    total_price = price_per_copy * copies

    return round(total_price, 2)


# --------------------------------------------------
# DOCUMENT ANALYSIS ENDPOINT
# --------------------------------------------------

@router.post("/analyze")
async def analyze_uploaded_document(
    document: UploadFile = File(...)
):
    try:
        extension = Path(
            document.filename or ""
        ).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Only PDF, JPG and PNG files are allowed"
            )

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

        try:
            result = analyze_document(
                file_content,
                extension
            )
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        return {
            "message": "Document analysed successfully",
            "filename": document.filename,
            **result
        }

    finally:
        await document.close()


# --------------------------------------------------
# CREATE ORDER ENDPOINT
# --------------------------------------------------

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
        extension = Path(
            document.filename or ""
        ).suffix.lower()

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

        if not customer_name.strip():
            raise HTTPException(
                status_code=400,
                detail="Customer name is required"
            )

        if not mobile.isdigit() or len(mobile) != 10:
            raise HTTPException(
                status_code=400,
                detail="Enter a valid 10-digit mobile number"
            )

        # Read document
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

        # Analyse document again on backend
        try:
            analysis = analyze_document(
                file_content,
                extension
            )

            information_pages = analysis[
                "information_pages"
            ]

            # Backend independently calculates price
            estimated_price = calculate_printing_price(
                information_pages,
                copies,
                color_mode,
                print_side
            )

        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        # Configure Cloudinary
        configure_cloudinary()

        # Generate Order ID
        order_id = "SX-" + uuid.uuid4().hex[:10].upper()

        stored_filename = (
            f"smart-xerox-documents/{order_id}{extension}"
        )

        # Upload private document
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
            "CLOUDINARY UPLOAD VERIFIED | public_id=%s | asset_id=%s",
            upload_result.get("public_id"),
            upload_result.get("asset_id")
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
                estimated_price,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'Pending')
            """,
            (
                order_id,
                customer_name.strip(),
                mobile,
                copies,
                color_mode,
                print_side,
                estimated_price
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

        logger.info(
            "ORDER CREATED | order_id=%s | information_pages=%s | blank_pages=%s | price=%s",
            order_id,
            information_pages,
            analysis["blank_pages"],
            estimated_price
        )

        return {
            "message": "Order submitted successfully",
            "order_id": order_id,
            "status": "Pending",
            "total_pages": analysis["total_pages"],
            "information_pages": information_pages,
            "blank_pages": analysis["blank_pages"],
            "copies": copies,
            "estimated_price": estimated_price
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
                logger.exception(
                    "CLOUDINARY CLEANUP ERROR"
                )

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

# --------------------------------------------------
# CUSTOMER ORDER TRACKING ENDPOINT
# --------------------------------------------------

@router.get("/track/{order_id}")
async def track_order(order_id: str):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                order_id,
                status,
                estimated_price,
                copies,
                color_mode,
                print_side,
                created_at
            FROM orders
            WHERE order_id = %s
            """,
            (order_id.strip().upper(),)
        )

        order = cursor.fetchone()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found. Please check your Order ID."
            )

        return {
            "order_id": order[0],
            "status": order[1],
            "estimated_price": float(order[2] or 0),
            "copies": order[3],
            "color_mode": order[4],
            "print_side": order[5],
            "created_at": str(order[6]) if order[6] else None
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("ORDER TRACKING ERROR")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve order details"
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
