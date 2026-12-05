import pyodbc


def get_connection():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost;"
        "DATABASE=ProfileServiceDB_New;"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;",
        timeout=5,
    )


if __name__ == "__main__":
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT DB_NAME()")
        print("Connected to:", cursor.fetchone()[0])

        cursor.execute(
            "SELECT COUNT(*) FROM sys.tables "
            "WHERE schema_id = SCHEMA_ID('CW2')"
        )
        print("CW2 tables:", cursor.fetchone()[0])

    except pyodbc.Error as error:
        print("Connection failed:", error)

    finally:
        if connection is not None:
            connection.close()