print("Testing database connection...")

from connection import create_connection

connection = create_connection()

if connection:
    connection.close()
    print("Database connection closed.")
    
else:
    print("Unable to establish database connection.")