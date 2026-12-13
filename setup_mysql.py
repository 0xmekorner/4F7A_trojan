import mysql.connector
from mysql.connector import Error

try:
    # Connect without specifying a database yet
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Nignigboy123",  # leave blank if no password set
        port=3306
    )
    cursor = connection.cursor()

    # Create the database
    cursor.execute("CREATE DATABASE IF NOT EXISTS ransom_db")
    print("✅ Database 'ransom_db' created.")

    # Use that database for next steps
    cursor.execute("USE ransom_db")

    # Create the table
    create_table_sql = """
    CREATE TABLE encryption_keys (
        id INT AUTO_INCREMENT PRIMARY KEY,
        password VARCHAR(255) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )"""

    cursor.execute(create_table_sql)
    print("✅ Table 'encryption_keys' created.")

    connection.commit()
    print("\n🎉 MySQL setup complete. You can now run your server.")

except Error as e:
    print(f"❌ MySQL error: {e}")
finally:
    if 'cursor' in locals():
        cursor.close()
