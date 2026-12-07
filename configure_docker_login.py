"""Run on Windows once to prepare the existing database for the Docker API."""

from pathlib import Path
import os
import secrets
import subprocess
import tempfile

import pyodbc


DATABASE = "ProfileServiceDB_New"
LOGIN = "profileservice_api"


class SetupError(Exception):
    pass


def configure(connection, directory):
    """Create a new login transactionally and retain its private configuration."""
    destination = directory / ".env.docker"
    if destination.exists():
        raise SetupError("A private .env.docker already exists. It has been kept unchanged.")

    cursor = connection.cursor()
    cursor.execute("SELECT DB_NAME(), CONVERT(INT, SERVERPROPERTY('IsIntegratedSecurityOnly'));")
    database, windows_only = cursor.fetchone()
    if database != DATABASE:
        raise SetupError("The management connection is not using ProfileServiceDB_New.")
    if windows_only != 0:
        raise SetupError("SQL authentication is not active. Save mixed authentication mode and restart SQL Server.")

    cursor.execute(
        "SELECT COUNT(*) FROM sys.dm_tcp_listener_states "
        "WHERE type_desc = 'TSQL' AND state_desc = 'ONLINE' AND port = 1433;"
    )
    if cursor.fetchone()[0] == 0:
        raise SetupError("SQL Server is not listening on TCP port 1433. Check TCP/IP and IPAll settings.")
    cursor.execute("SELECT SUSER_ID(?), USER_ID(?);", (LOGIN, LOGIN))
    if any(value is not None for value in cursor.fetchone()):
        raise SetupError("The profileservice_api login or user already exists. Its password and permissions were kept unchanged.")

    password = secrets.token_urlsafe(32) + "aA1!"
    configuration = (
        "SQLSERVER_HOST=host.docker.internal\n"
        "SQLSERVER_PORT=1433\n"
        f"SQLSERVER_DATABASE={DATABASE}\n"
        f"SQLSERVER_USER={LOGIN}\n"
        f"SQLSERVER_PASSWORD={password}\n"
        "SQLSERVER_TRUST_CERTIFICATE=yes\n"
    )
    pending = None
    committed = False
    try:
        # Save the generated credential privately before committing its login.
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", prefix=".env.docker.",
            suffix=".pending", dir=directory, delete=False,
        ) as handle:
            pending = Path(handle.name)
            handle.write(configuration)
            handle.flush()
            os.fsync(handle.fileno())

        # CREATE LOGIN needs a password literal. The generated password has no
        # quote characters; escaping is retained here for correctness.
        literal = password.replace("'", "''")
        cursor.execute(
            f"CREATE LOGIN [{LOGIN}] WITH PASSWORD = N'{literal}', "
            f"CHECK_POLICY = ON, CHECK_EXPIRATION = OFF, DEFAULT_DATABASE = [{DATABASE}];"
        )
        cursor.execute(f"CREATE USER [{LOGIN}] FOR LOGIN [{LOGIN}] WITH DEFAULT_SCHEMA = [CW2];")
        cursor.execute(
            f"GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::[CW2] TO [{LOGIN}];"
        )
        connection.commit()
        committed = True
        # Do not overwrite an unrelated file created while setup was running.
        if destination.exists():
            raise SetupError("A configuration file appeared during setup. The pending credential file has been retained.")
        pending.rename(destination)
    except Exception:
        if not committed:
            connection.rollback()
            if pending is not None:
                pending.unlink(missing_ok=True)
        elif pending is not None and pending.exists():
            print("The SQL login was created. Its private configuration is retained in:", pending.name)
        raise


def main():
    directory = Path(__file__).resolve().parent
    if (directory / ".env.docker").exists():
        print("Private .env.docker already exists; it has been kept unchanged.")
        return 0
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", ".env.docker"], cwd=directory, check=False,
    )
    if result.returncode != 0:
        print("Add .env.docker to .gitignore before running this helper.")
        return 1

    connection = None
    try:
        # This management connection uses the Windows account that owns the
        # existing coursework database, independently of Docker's SQL login.
        connection = pyodbc.connect(
            "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;"
            "DATABASE=ProfileServiceDB_New;Trusted_Connection=yes;"
            "Encrypt=yes;TrustServerCertificate=yes;", timeout=5,
        )
        configure(connection, directory)
        print("Docker SQL login ready. Private .env.docker saved.")
        print("The generated password is not displayed.")
        return 0
    except SetupError as error:
        print(error)
        return 1
    except pyodbc.Error as error:
        if connection is not None:
            connection.rollback()
        # SQL text can include a generated password, so omit exception text.
        print("SQL setup failed. SQLSTATE:", str(error.args[0])[:5] if error.args else "unknown")
        return 1
    except OSError:
        print("Could not read or save a required local file. Check folder access and the Git command.")
        return 1
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
