import logging
import pyodbc

from connexion.context import context
from db import get_connection


def health():
    connection = None

    try:
        connection = get_connection()
        connection.cursor().execute("SELECT 1").fetchone()

        return {"status": "ok", "database": "connected"}, 200

    except pyodbc.Error:
        logging.exception("Database health check failed")

        return {"status": "error", "database": "unavailable"}, 503

    finally:
        if connection is not None:
            connection.close()

def check_auth(): 
    email = context["token_info"]["sub"]

    return {
        "authenticated": True,
        "email": email,
    }, 200