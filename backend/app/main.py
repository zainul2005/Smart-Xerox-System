
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import get_connection
from app.routes.orders import router as orders_router
from app.routes.admin import router as admin_router

app = FastAPI(
    title="Smart Xerox API",
    description="Online Xerox Order Management System",
    version="1.0.0"
)

# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://smart-xerox-system1.vercel.app",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
        "http://localhost:8080",
        "http://127.0.0.1:8080"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(orders_router)
app.include_router(admin_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Smart Xerox API",
        "status": "Running"
    }


@app.get("/health")
def health():
    return {"status": "Healthy"}


@app.get("/database-test")
def database_test():
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        result = cursor.fetchone()

        cursor.close()
        connection.close()

        return {
            "message": "MySQL Connected Successfully",
            "database": result[0],
            "status": "Connected"
        }

    except Exception as error:
        return {
            "message": "Database Connection Failed",
            "error": str(error)
        }
