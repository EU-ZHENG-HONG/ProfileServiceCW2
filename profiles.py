"""Create and read the profile belonging to the authenticated account."""

import logging

import pyodbc
from connexion.context import context

from db import get_connection


logger = logging.getLogger(__name__)
PROFILE_FIELDS = ("UserID", "Username", "Email", "Location", "Role")


def _profile_from_row(row):
    if row is None or len(row) != len(PROFILE_FIELDS):
        raise RuntimeError("The SQL procedure returned an unexpected profile result.")
    return dict(zip(PROFILE_FIELDS, row))


def _rollback(connection):
    if connection is not None:
        try:
            connection.rollback()
        except pyodbc.Error:
            logger.exception("Could not roll back the profile transaction.")


def _close(connection):
    if connection is not None:
        try:
            connection.close()
        except pyodbc.Error:
            logger.exception("Could not close the profile connection.")


def create_profile(body):
    """Create one profile per verified email using CW2.AddUser."""
    email = context["token_info"]["sub"]
    username = body["username"].strip()

    if not username:
        return {"detail": "Username must contain at least one non-space character."}, 400

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT UserID FROM CW2.[USER] WHERE Email = ?;",
            (email,),
        )
        if cursor.fetchone() is not None:
            return {"detail": "This login already has a profile."}, 409

        # Email is supplied by authentication. SQL generates the ID and defaults.
        cursor.execute(
            "EXEC CW2.AddUser @Username = ?, @Email = ?;",
            (username, email),
        )
        profile = _profile_from_row(cursor.fetchone())

        # This commits both the profile and its automatically created trigger log.
        connection.commit()
        return profile, 201, {"Location": "/profiles/me"}

    except pyodbc.IntegrityError as error:
        _rollback(connection)
        # The database index also prevents simultaneous requests creating duplicates.
        if "ux_cw2_user_email" in str(error).lower():
            return {"detail": "This login already has a profile."}, 409
        logger.exception("Profile creation violated a database rule.")
        return {"detail": "Could not create the profile."}, 500

    except pyodbc.OperationalError:
        _rollback(connection)
        logger.exception("The profile database is unavailable.")
        return {"detail": "Profile service is temporarily unavailable."}, 503

    except pyodbc.Error:
        _rollback(connection)
        logger.exception("SQL profile creation failed.")
        return {"detail": "Could not create the profile."}, 500

    finally:
        _close(connection)


def get_my_profile():
    """Read the profile selected by the verified email, without a client-supplied ID."""
    email = context["token_info"]["sub"]
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT UserID, Username, Email, Location, Role "
            "FROM CW2.[USER] WHERE Email = ?;",
            (email,),
        )
        row = cursor.fetchone()

        if row is None:
            return {"detail": "No profile exists for this account. Create one first."}, 404

        return _profile_from_row(row), 200

    except pyodbc.OperationalError:
        logger.exception("The profile database is unavailable.")
        return {"detail": "Profile service is temporarily unavailable."}, 503

    except pyodbc.Error:
        logger.exception("SQL profile lookup failed.")
        return {"detail": "Could not load the profile."}, 500

    finally:
        _close(connection)
