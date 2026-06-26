import mysql.connector

try:
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Uthra@0310",
        database="student"
    )

    print("✅ Connection Successful!")

except mysql.connector.Error as err:
    print("❌ Connection Failed!")
    print("Error:", err)