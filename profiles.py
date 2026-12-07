"""Create, read, update and delete the authenticated account's profile."""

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


def _profile_for_write(cursor, email):
    """Keep the selected profile stable until this write transaction finishes."""
    cursor.execute(
        "SELECT UserID, Username, Email, Location, Role "
        "FROM CW2.[USER] WITH (UPDLOCK, HOLDLOCK) WHERE Email = ?;",
        (email,),
    )
    row = cursor.fetchone()
    return _profile_from_row(row) if row is not None else None


def _finish_procedure(cursor):
    """Consume results so any SQL procedure error is raised before committing."""
    while cursor.nextset():
        pass


def update_my_profile(body):
    """Change the caller's username/location while preserving identity and role."""
    email = context["token_info"]["sub"]
    cleaned = {}
    for field in ("username", "location"):
        if field in body:
            value = body[field].strip()
            if not value:
                return {"detail": f"{field.capitalize()} must not be blank."}, 400
            cleaned[field] = value

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        current = _profile_for_write(cursor, email)

        if current is None:
            return {"detail": "No profile exists for this account. Create one first."}, 404

        # Values absent from the PATCH request retain their current values.
        username = cleaned.get("username", current["Username"])
        location = cleaned.get("location", current["Location"])
        cursor.execute(
            "SET NOCOUNT ON; SET ARITHABORT ON; "
            "EXEC CW2.UpdateUser @UserID = ?, @Username = ?, "
            "@Location = ?, @Role = ?;",
            (current["UserID"], username, location, current["Role"]),
        )
        _finish_procedure(cursor)

        cursor.execute(
            "SELECT UserID, Username, Email, Location, Role "
            "FROM CW2.[USER] WHERE UserID = ?;",
            (current["UserID"],),
        )
        profile = _profile_from_row(cursor.fetchone())
        connection.commit()
        return profile, 200

    except pyodbc.OperationalError:
        _rollback(connection)
        logger.exception("The profile database is unavailable during update.")
        return {"detail": "Profile service is temporarily unavailable."}, 503

    except pyodbc.Error:
        _rollback(connection)
        logger.exception("SQL profile update failed.")
        return {"detail": "Could not update the profile."}, 500

    finally:
        _close(connection)


def delete_my_profile():
    """Delete the caller's profile and related data using CW2.DeleteUser."""
    email = context["token_info"]["sub"]
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()
        current = _profile_for_write(cursor, email)

        if current is None:
            return {"detail": "No profile exists for this account."}, 404

        # The procedure removes activity, privacy and log rows before the user.
        cursor.execute(
            "SET NOCOUNT ON; SET ARITHABORT ON; "
            "EXEC CW2.DeleteUser @UserID = ?;",
            (current["UserID"],),
        )
        _finish_procedure(cursor)
        connection.commit()
        return None, 204

    except pyodbc.OperationalError:
        _rollback(connection)
        logger.exception("The profile database is unavailable during deletion.")
        return {"detail": "Profile service is temporarily unavailable."}, 503

    except pyodbc.Error:
        _rollback(connection)
        logger.exception("SQL profile deletion failed.")
        return {"detail": "Could not delete the profile."}, 500

    finally:
        _close(connection)
