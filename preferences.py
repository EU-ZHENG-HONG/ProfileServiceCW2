"""Read and change the verified account's activity and privacy preferences."""

import logging

import pyodbc
from connexion.context import context

from db import get_connection
from profiles import _close, _profile_for_write, _rollback


logger = logging.getLogger(__name__)
ACTIVITY_FIELDS = ("ActivityID", "ActivityName")
CATEGORY_FIELDS = ("CategoryID", "CategoryName")
LEVEL_FIELDS = ("PrivacyLevelID", "LevelName")
PRIVACY_FIELDS = ("CategoryID", "CategoryName", "PrivacyLevelID", "LevelName")


def _rows(cursor, fields):
    return [dict(zip(fields, row)) for row in cursor.fetchall()]


def _catalogue(sql, fields):
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(sql)
        return _rows(cursor, fields), 200
    except pyodbc.OperationalError:
        logger.exception("The preference catalogue database is unavailable.")
        return {"detail": "Profile service is temporarily unavailable."}, 503
    except pyodbc.Error:
        logger.exception("Could not read a preference catalogue.")
        return {"detail": "Could not load the preference choices."}, 500
    finally:
        _close(connection)


def list_activities():
    """List available preferred activities; no recorded hikes are stored here."""
    return _catalogue(
        "SELECT ActivityID, ActivityName FROM CW2.ACTIVITY ORDER BY ActivityID;",
        ACTIVITY_FIELDS,
    )


def list_privacy_categories():
    return _catalogue(
        "SELECT CategoryID, CategoryName FROM CW2.PRIVACY_CATEGORY ORDER BY CategoryID;",
        CATEGORY_FIELDS,
    )


def list_privacy_levels():
    return _catalogue(
        "SELECT PrivacyLevelID, LevelName FROM CW2.PRIVACY_LEVEL ORDER BY PrivacyLevelID;",
        LEVEL_FIELDS,
    )


def _load_preferences(cursor, user_id):
    cursor.execute(
        "SELECT a.ActivityID, a.ActivityName "
        "FROM CW2.USER_ACTIVITY AS ua "
        "JOIN CW2.ACTIVITY AS a ON a.ActivityID = ua.ActivityID "
        "WHERE ua.UserID = ? ORDER BY a.ActivityID;",
        (user_id,),
    )
    activities = _rows(cursor, ACTIVITY_FIELDS)
    cursor.execute(
        "SELECT c.CategoryID, c.CategoryName, p.PrivacyLevelID, p.LevelName "
        "FROM CW2.USER_PRIVACY AS up "
        "JOIN CW2.PRIVACY_CATEGORY AS c ON c.CategoryID = up.CategoryID "
        "JOIN CW2.PRIVACY_LEVEL AS p ON p.PrivacyLevelID = up.PrivacyLevelID "
        "WHERE up.UserID = ? ORDER BY c.CategoryID;",
        (user_id,),
    )
    return {"activities": activities, "privacy": _rows(cursor, PRIVACY_FIELDS)}


def get_my_preferences():
    email = context["token_info"]["sub"]
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT UserID FROM CW2.[USER] WHERE Email = ?;", (email,))
        row = cursor.fetchone()
        if row is None:
            return {"detail": "No profile exists for this account. Create one first."}, 404
        return _load_preferences(cursor, row[0]), 200
    except pyodbc.OperationalError:
        logger.exception("The preference database is unavailable.")
        return {"detail": "Profile service is temporarily unavailable."}, 503
    except pyodbc.Error:
        logger.exception("Could not read the account's preferences.")
        return {"detail": "Could not load the preferences."}, 500
    finally:
        _close(connection)


def _clean_request(body):
    """Schema checks handle shapes; reject blank IDs and repeated categories here."""
    activities = [value.strip() for value in body["activity_ids"]]
    privacy = [
        (item["category_id"].strip(), item["privacy_level_id"].strip())
        for item in body["privacy_settings"]
    ]
    if any(not value for value in activities) or any(
        not category or not level for category, level in privacy
    ):
        raise ValueError("Preference IDs must not be blank.")
    if len(set(activities)) != len(activities):
        raise ValueError("Each preferred activity may appear only once.")
    categories = [category for category, _ in privacy]
    if len(set(categories)) != len(categories):
        raise ValueError("Each privacy category may appear only once.")
    return activities, privacy


def _unknown_ids(cursor, activities, privacy):
    """Validate every selected ID before removing any existing preference."""
    cursor.execute("SELECT ActivityID FROM CW2.ACTIVITY;")
    activity_ids = {row[0] for row in cursor.fetchall()}
    cursor.execute("SELECT CategoryID FROM CW2.PRIVACY_CATEGORY;")
    category_ids = {row[0] for row in cursor.fetchall()}
    cursor.execute("SELECT PrivacyLevelID FROM CW2.PRIVACY_LEVEL;")
    level_ids = {row[0] for row in cursor.fetchall()}
    return (
        any(value not in activity_ids for value in activities)
        or any(category not in category_ids for category, _ in privacy)
        or any(level not in level_ids for _, level in privacy)
    )


def _delete_preferences(cursor, user_id):
    cursor.execute("DELETE FROM CW2.USER_ACTIVITY WHERE UserID = ?;", (user_id,))
    cursor.execute("DELETE FROM CW2.USER_PRIVACY WHERE UserID = ?;", (user_id,))


def replace_my_preferences(body):
    """Replace both preference lists together, keeping profile identity and role."""
    try:
        activities, privacy = _clean_request(body)
    except ValueError as error:
        return {"detail": str(error)}, 400

    email = context["token_info"]["sub"]
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        current = _profile_for_write(cursor, email)
        if current is None:
            return {"detail": "No profile exists for this account. Create one first."}, 404

        if _unknown_ids(cursor, activities, privacy):
            _rollback(connection)
            return {"detail": "An activity, category or privacy level ID does not exist."}, 400

        # One transaction protects both lists, including failures during inserts.
        cursor.execute("SET XACT_ABORT ON; SET ARITHABORT ON;")
        user_id = current["UserID"]
        _delete_preferences(cursor, user_id)
        if activities:
            cursor.executemany(
                "INSERT INTO CW2.USER_ACTIVITY (UserID, ActivityID) VALUES (?, ?);",
                [(user_id, activity_id) for activity_id in activities],
            )
        if privacy:
            cursor.executemany(
                "INSERT INTO CW2.USER_PRIVACY "
                "(UserID, CategoryID, PrivacyLevelID) VALUES (?, ?, ?);",
                [(user_id, category, level) for category, level in privacy],
            )
        result = _load_preferences(cursor, user_id)
        connection.commit()
        return result, 200
    except pyodbc.IntegrityError:
        _rollback(connection)
        logger.exception("A preference choice changed or violated a database rule.")
        return {"detail": "A selected preference is no longer available."}, 400
    except pyodbc.OperationalError:
        _rollback(connection)
        logger.exception("The preference database is unavailable during replacement.")
        return {"detail": "Profile service is temporarily unavailable."}, 503
    except pyodbc.Error:
        _rollback(connection)
        logger.exception("Could not replace the account's preferences.")
        return {"detail": "Could not save the preferences."}, 500
    finally:
        _close(connection)


def delete_my_preferences():
    """Clear both lists while keeping the profile and its creation log."""
    email = context["token_info"]["sub"]
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        current = _profile_for_write(cursor, email)
        if current is None:
            return {"detail": "No profile exists for this account. Create one first."}, 404
        cursor.execute("SET XACT_ABORT ON; SET ARITHABORT ON;")
        _delete_preferences(cursor, current["UserID"])
        connection.commit()
        return None, 204
    except pyodbc.OperationalError:
        _rollback(connection)
        logger.exception("The preference database is unavailable during clearing.")
        return {"detail": "Profile service is temporarily unavailable."}, 503
    except pyodbc.Error:
        _rollback(connection)
        logger.exception("Could not clear the account's preferences.")
        return {"detail": "Could not clear the preferences."}, 500
    finally:
        _close(connection)
