
from pwdlib import PasswordHash
from app.database import get_connection

password_hash = PasswordHash.recommended()

username = input("Enter admin username: ").strip()
password = input("Enter admin password: ")

if not username or not password:
    print("Username and password are required.")
    raise SystemExit

hashed_password = password_hash.hash(password)

connection = get_connection()
cursor = connection.cursor()

try:
    cursor.execute(
        """
        INSERT INTO admins (username, password_hash)
        VALUES (%s, %s)
        """,
        (username, hashed_password)
    )

    connection.commit()
    print("Admin account created successfully!")

except Exception as error:
    connection.rollback()
    print("Error:", error)

finally:
    cursor.close()
    connection.close()
