import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv()


def get_connection():
    config = {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME")
    }

    if os.getenv("DB_SSL_ENABLED", "false").lower() == "true":
        config.update({
            "ssl_disabled": False,
            "ssl_verify_cert": True,
            "ssl_verify_identity": True,
            "ssl_ca": os.getenv(
                "DB_SSL_CA",
                "/etc/ssl/certs/ca-certificates.crt"
            )
        })

    return mysql.connector.connect(**config)