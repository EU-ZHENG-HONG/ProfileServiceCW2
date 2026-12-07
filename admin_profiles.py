"""Administrator-only access to profiles and their saved preferences."""

import logging

import pyodbc
from connexion.context import context

from db import get_connection
from preferences import _clean_request, _delete_preferences, _load_preferences, _unknown_ids
from profiles import PROFILE_FIELDS, _close, _finish_procedure, _profile_from_row, _rollback


logger = logging.getLogger(__name__)


def _admin_call(action, user_id=None, write=False):
    """Check the stored role before reading or changing any selected profile."""
    email = context["token_info"]["sub"]
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Keep the role check valid until this transaction ends. Authentication
        # supplies the email; an Admin role must exist in this local database.
        cursor.execute(
            "SELECT UserID, Role FROM CW2.[USER] WITH (HOLDLOCK) WHERE Email = ?;",
            (email,),
        )
        actor = cursor.fetchone()
        if actor is None or actor[1] != "Admin":
            return {"detail": "Administrator role is required."}, 403

        target = None
        if user_id is not None:
            lock_hint = "WITH (UPDLOCK, HOLDLOCK)" if write else "WITH (HOLDLOCK)"
            cursor.execute(
                "SELECT UserID, Username, Email, Location, Role "
                "FROM CW2.[USER] " + lock_hint + " WHERE UserID = ?;",
                (user_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return {"detail": "The selected profile does not exist."}, 404
            target = _profile_from_row(row)

        result = action(cursor, target)
        if write:
            if 200 <= result[1] < 300:
                connection.commit()
            else:
                _rollback(connection)
        return result

    except ValueError as error:
        _rollback(connection)
        return {"detail": str(error)}, 400
    except pyodbc.IntegrityError:
        _rollback(connection)
        logger.exception("An administrator change violated a database rule.")
        return {"detail": "A selected value no longer satisfies the database rules."}, 400
    except pyodbc.OperationalError:
        _rollback(connection)
        logger.exception("The administrator profile database is unavailable.")
        return {"detail": "Profile service is temporarily unavailable."}, 503
    except pyodbc.Error:
        _rollback(connection)
        logger.exception("An administrator profile operation failed.")
        return {"detail": "Could not complete the administrator request."}, 500
    finally:
        _close(connection)


def list_profiles(limit=50, offset=0):
    def action(cursor, target):
        cursor.execute(
            "SELECT UserID, Username, Email, Location, Role FROM CW2.[USER] "
            "ORDER BY UserID OFFSET ? ROWS FETCH NEXT ? ROWS ONLY;",
            (offset, limit),
        )
        return [dict(zip(PROFILE_FIELDS, row)) for row in cursor.fetchall()], 200

    return _admin_call(action)


def get_profile(user_id):
    return _admin_call(lambda cursor, target: (target, 200), user_id=user_id)


def update_profile(user_id, body):
    cleaned = {}
    for field in ("username", "location"):
        if field in body:
            value = body[field].strip()
            if not value:
                return {"detail": f"{field.capitalize()} must not be blank."}, 400
            cleaned[field] = value

    def action(cursor, target):
        # Identity and role cannot be reassigned through a profile PATCH.
        cursor.execute(
            "SET NOCOUNT ON; SET ARITHABORT ON; "
            "EXEC CW2.UpdateUser @UserID = ?, @Username = ?, @Location = ?, @Role = ?;",
            (
                target["UserID"],
                cleaned.get("username", target["Username"]),
                cleaned.get("location", target["Location"]),
                target["Role"],
            ),
        )
        _finish_procedure(cursor)
        cursor.execute(
            "SELECT UserID, Username, Email, Location, Role FROM CW2.[USER] WHERE UserID = ?;",
            (target["UserID"],),
        )
        return _profile_from_row(cursor.fetchone()), 200

    return _admin_call(action, user_id=user_id, write=True)


def delete_profile(user_id):
    def action(cursor, target):
        cursor.execute(
            "SET NOCOUNT ON; SET ARITHABORT ON; EXEC CW2.DeleteUser @UserID = ?;",
            (target["UserID"],),
        )
        _finish_procedure(cursor)
        return None, 204

    return _admin_call(action, user_id=user_id, write=True)


def get_preferences(user_id):
    def action(cursor, target):
        return _load_preferences(cursor, target["UserID"]), 200

    return _admin_call(action, user_id=user_id)


def replace_preferences(user_id, body):
    try:
        activities, privacy = _clean_request(body)
    except ValueError as error:
        return {"detail": str(error)}, 400

    def action(cursor, target):
        if _unknown_ids(cursor, activities, privacy):
            raise ValueError("An activity, category or privacy level ID does not exist.")
        cursor.execute("SET XACT_ABORT ON; SET ARITHABORT ON;")
        target_id = target["UserID"]
        _delete_preferences(cursor, target_id)
        if activities:
            cursor.executemany(
                "INSERT INTO CW2.USER_ACTIVITY (UserID, ActivityID) VALUES (?, ?);",
                [(target_id, activity_id) for activity_id in activities],
            )
        if privacy:
            cursor.executemany(
                "INSERT INTO CW2.USER_PRIVACY (UserID, CategoryID, PrivacyLevelID) VALUES (?, ?, ?);",
                [(target_id, category, level) for category, level in privacy],
            )
        return _load_preferences(cursor, target_id), 200

    return _admin_call(action, user_id=user_id, write=True)


def delete_preferences(user_id):
    def action(cursor, target):
        cursor.execute("SET XACT_ABORT ON; SET ARITHABORT ON;")
        _delete_preferences(cursor, target["UserID"])
        return None, 204

    return _admin_call(action, user_id=user_id, write=True)
