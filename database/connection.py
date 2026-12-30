import pyodbc


def create_connection():
    
    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=LAPTOP-A2N51KPD\\SQLEXPRESS;"
        "DATABASE=PersonalExpenseTracker;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    try:
        connection = pyodbc.connect(connection_string)
        print("Database connected successfully!")
        return connection

    except pyodbc.Error as error:
        print("Database connection failed:", error)
        return None