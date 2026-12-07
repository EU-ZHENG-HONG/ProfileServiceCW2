"""Windows development connection or environment-configured SQL login."""

import os
import platform

import pyodbc


def _odbc_value(value):
    """Quote connection values, including passwords containing ; or }."""
    return "{" + value.replace("}", "}}") + "}"


def get_connection():
    windows = platform.system() == "Windows"
    host = os.environ.get("SQLSERVER_HOST", "localhost" if windows else "host.docker.internal")
    database = os.environ.get("SQLSERVER_DATABASE", "ProfileServiceDB_New")
    driver = os.environ.get("SQLSERVER_DRIVER", "ODBC Driver 18 for SQL Server")
    username = os.environ.get("SQLSERVER_USER", "")
    password = os.environ.get("SQLSERVER_PASSWORD", "")
    port = os.environ.get("SQLSERVER_PORT", "")
    trust = os.environ.get("SQLSERVER_TRUST_CERTIFICATE", "yes").lower()

    if port:
        if not port.isdigit() or not 1 <= int(port) <= 65535:
            raise pyodbc.OperationalError("SQLSERVER_PORT must be between 1 and 65535.")
        host = "tcp:" + host + "," + port
    if trust not in ("yes", "no"):
        raise pyodbc.OperationalError("SQLSERVER_TRUST_CERTIFICATE must be yes or no.")

    settings = [("DRIVER", driver), ("SERVER", host), ("DATABASE", database)]
    if username and password:
        settings.extend([("UID", username), ("PWD", password)])
    elif windows and not username and not password:
        settings.append(("Trusted_Connection", "yes"))
    else:
        # The endpoint's existing database-error handler returns HTTP 503.
        raise pyodbc.OperationalError("Configure SQLSERVER_USER and SQLSERVER_PASSWORD for SQL login.")

    settings.extend([("Encrypt", "yes"), ("TrustServerCertificate", trust)])
    connection_string = "".join(key + "=" + _odbc_value(value) + ";" for key, value in settings)
    return pyodbc.connect(connection_string, timeout=5)


if __name__ == "__main__":
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT DB_NAME()")
        print("Connected to:", cursor.fetchone()[0])
        cursor.execute("SELECT COUNT(*) FROM sys.tables WHERE schema_id = SCHEMA_ID('CW2')")
        print("CW2 tables:", cursor.fetchone()[0])
    except pyodbc.Error:
        print("Connection failed. Check SQL Server availability and connection settings.")
    finally:
        if connection is not None:
            connection.close()
