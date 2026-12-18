from getpass import getpass
from pwdlib import PasswordHash
from app.database import get_connection

password_hash = PasswordHash.recommended()

username = input("Enter admin username: ").strip()
new_password = getpass("Enter new password: ")

if not username or not new_password:
    print("Username and password are required.")
    raise SystemExit

hashed_password = password_hash.hash(new_password)

connection = get_connection()
cursor = connection.cursor()

try:
    cursor.execute(
        """
        UPDATE admins
        SET password_hash = %s
        WHERE username = %s
        """,
        (hashed_password, username)
    )

    connection.commit()

    if cursor.rowcount:
        print("Admin password reset successfully!")
    else:
        print("Username not found.")

finally:
    cursor.close()
    connection.close()