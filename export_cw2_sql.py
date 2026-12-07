"""Read the local CW2 schema and export a fresh-install SQL script.

Run from Windows with the database owner's Windows account. No database writes
are made. Only the three public catalogue tables contribute data; profiles,
preferences, logs, SQL logins and credentials are never exported.
"""

from collections import defaultdict
from pathlib import Path
import argparse
import os
import re
import tempfile


DATABASE = "ProfileServiceDB_New"
TABLES = {"USER", "ACTIVITY", "USER_ACTIVITY", "PRIVACY_CATEGORY",
          "PRIVACY_LEVEL", "USER_PRIVACY", "USER_LOG"}
CATALOGUES = {
    "ACTIVITY": ("ActivityID", "ActivityName"),
    "PRIVACY_CATEGORY": ("CategoryID", "CategoryName"),
    "PRIVACY_LEVEL": ("PrivacyLevelID", "LevelName"),
}
MODULES = {"AddUser", "GetUserByID", "UpdateUser", "DeleteUser",
           "UserProfileView", "trg_LogNewUser"}


class ExportError(Exception):
    pass


def ident(value):
    return "[" + value.replace("]", "]]") + "]"


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, str):
        return "N'" + value.replace("'", "''") + "'"
    raise ExportError("Catalogue data must contain text or NULL values only.")


def qualified(table):
    return "[CW2]." + ident(table)


def rows(cursor, sql, *params):
    cursor.execute(sql, *params)
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def sql_type(column):
    name = column["type_name"].lower()
    if column["is_user_defined"] or column["is_computed"]:
        raise ExportError("Computed columns and user-defined types need a separate export.")
    if name in {"varchar", "char", "nvarchar", "nchar", "varbinary", "binary"}:
        length = int(column["max_length"])
        size = "MAX" if length == -1 else str(length // 2 if name.startswith("n") else length)
        return name + "(" + size + ")"
    if name in {"decimal", "numeric"}:
        return f"{name}({column['precision']},{column['scale']})"
    if name in {"datetime2", "datetimeoffset", "time"}:
        return f"{name}({column['scale']})"
    if name in {"int", "bigint", "smallint", "tinyint", "bit", "datetime",
                "smalldatetime", "date", "money", "smallmoney", "real",
                "uniqueidentifier"}:
        return name
    raise ExportError("Unsupported column type: " + name)


def read_snapshot(cursor):
    cursor.execute("SET LOCK_TIMEOUT 5000; SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;")
    cursor.execute("SELECT DB_NAME(), HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'VIEW DEFINITION');")
    database, allowed = cursor.fetchone()
    if database != DATABASE or allowed != 1:
        raise ExportError("Use the Windows account that owns ProfileServiceDB_New (VIEW DEFINITION required).")

    tables = rows(cursor, """
        SELECT name, temporal_type, is_memory_optimized FROM sys.tables
        WHERE schema_id = SCHEMA_ID('CW2') ORDER BY name;
    """)
    if {t["name"] for t in tables} != TABLES:
        raise ExportError("Expected exactly the seven CW2 tables. No output was written.")
    if any(t["temporal_type"] or t["is_memory_optimized"] for t in tables):
        raise ExportError("Temporal or memory-optimised tables need a separate export.")
    columns = rows(cursor, """
        SELECT t.name AS table_name, c.name, c.column_id, ty.name AS type_name,
               ty.is_user_defined, c.max_length, c.precision, c.scale,
               c.is_nullable, c.is_computed, c.collation_name,
               CONVERT(bigint, ic.seed_value) AS identity_seed,
               CONVERT(bigint, ic.increment_value) AS identity_increment,
               dc.name AS default_name, dc.definition AS default_definition
        FROM sys.tables t JOIN sys.columns c ON c.object_id = t.object_id
        JOIN sys.types ty ON ty.user_type_id = c.user_type_id
        LEFT JOIN sys.identity_columns ic ON ic.object_id = c.object_id AND ic.column_id = c.column_id
        LEFT JOIN sys.default_constraints dc ON dc.object_id = c.default_object_id
        WHERE t.schema_id = SCHEMA_ID('CW2') ORDER BY t.name, c.column_id;
    """)
    email = [c for c in columns if c["table_name"] == "USER" and c["name"] == "Email"]
    if len(email) != 1 or email[0]["type_name"] != "varchar" or email[0]["max_length"] != 254:
        raise ExportError("The current USER.Email varchar(254) column was not found.")
    indexes = rows(cursor, """
        SELECT t.name AS table_name, i.index_id, i.name, i.type_desc, i.is_unique,
               i.is_primary_key, i.is_unique_constraint, i.filter_definition,
               i.is_disabled, i.is_hypothetical, c.name AS column_name,
               ix.key_ordinal, ix.is_descending_key, ix.is_included_column
        FROM sys.tables t JOIN sys.indexes i ON i.object_id = t.object_id
        JOIN sys.index_columns ix ON ix.object_id = i.object_id AND ix.index_id = i.index_id
        JOIN sys.columns c ON c.object_id = ix.object_id AND c.column_id = ix.column_id
        WHERE t.schema_id = SCHEMA_ID('CW2') AND i.index_id > 0
        ORDER BY t.name, i.index_id, ix.key_ordinal, ix.index_column_id;
    """)
    if not any(i["name"] == "UX_CW2_USER_Email" and i["is_unique"]
               and i["filter_definition"] for i in indexes):
        raise ExportError("The filtered unique email index was not found.")
    checks = rows(cursor, """
        SELECT t.name AS table_name, ck.name, ck.definition,
               ck.is_disabled, ck.is_not_trusted, ck.is_not_for_replication
        FROM sys.check_constraints ck JOIN sys.tables t ON t.object_id = ck.parent_object_id
        WHERE t.schema_id = SCHEMA_ID('CW2') ORDER BY t.name, ck.name;
    """)
    foreign_keys = rows(cursor, """
        SELECT fk.name, pt.name AS table_name, pc.name AS column_name,
               rs.name AS ref_schema, rt.name AS ref_table, rc.name AS ref_column,
               fk.delete_referential_action_desc AS delete_action,
               fk.update_referential_action_desc AS update_action,
               fk.is_disabled, fk.is_not_trusted, fk.is_not_for_replication
        FROM sys.foreign_keys fk
        JOIN sys.foreign_key_columns fc ON fc.constraint_object_id = fk.object_id
        JOIN sys.tables pt ON pt.object_id = fk.parent_object_id
        JOIN sys.columns pc ON pc.object_id = pt.object_id AND pc.column_id = fc.parent_column_id
        JOIN sys.tables rt ON rt.object_id = fk.referenced_object_id
        JOIN sys.schemas rs ON rs.schema_id = rt.schema_id
        JOIN sys.columns rc ON rc.object_id = rt.object_id AND rc.column_id = fc.referenced_column_id
        WHERE pt.schema_id = SCHEMA_ID('CW2') ORDER BY fk.name, fc.constraint_column_id;
    """)
    sequences = rows(cursor, """
        SELECT s.name, ty.name AS type_name,
               CONVERT(bigint, s.start_value) AS start_value,
               CONVERT(bigint, s.increment) AS increment_value,
               CONVERT(bigint, s.minimum_value) AS minimum_value,
               CONVERT(bigint, s.maximum_value) AS maximum_value,
               s.is_cycling, s.is_cached, s.cache_size
        FROM sys.sequences s JOIN sys.types ty ON ty.user_type_id = s.user_type_id
        WHERE s.schema_id = SCHEMA_ID('CW2') ORDER BY s.name;
    """)
    if {s["name"] for s in sequences} != {"ProfileUserIdSeq"}:
        raise ExportError("Expected the ProfileUserIdSeq sequence.")
    modules = rows(cursor, """
        SELECT o.name, o.type, m.definition, m.uses_ansi_nulls,
               m.uses_quoted_identifier, m.execute_as_principal_id,
               COALESCE(tr.is_disabled, 0) AS is_disabled
        FROM sys.objects o JOIN sys.sql_modules m ON m.object_id = o.object_id
        LEFT JOIN sys.triggers tr ON tr.object_id = o.object_id
        WHERE o.schema_id = SCHEMA_ID('CW2') AND o.type IN ('P', 'V', 'TR', 'FN', 'IF', 'TF')
        ORDER BY CASE o.type WHEN 'V' THEN 1 WHEN 'P' THEN 2 WHEN 'TR' THEN 3 ELSE 0 END, o.name;
    """)
    # Fail closed rather than silently omitting an unknown dependency or module.
    if {m["name"].casefold() for m in modules} != {n.casefold() for n in MODULES} or any(m["type"].strip() not in {"P", "V", "TR"} for m in modules):
        raise ExportError("The CW2 stored objects differ from the six expected objects; review them before exporting.")
    for module in modules:
        if not module["definition"] or not module["uses_ansi_nulls"] or not module["uses_quoted_identifier"]:
            raise ExportError("A stored module is unreadable or has unsupported SET options.")
        if module["execute_as_principal_id"] not in (None, -2) or module["is_disabled"]:
            raise ExportError("A stored module has a custom execution account or is disabled.")
    catalogue_data = {}
    for table, names in CATALOGUES.items():
        actual = [c["name"] for c in columns if c["table_name"] == table]
        if actual != list(names):
            raise ExportError("Unexpected catalogue columns in " + table)
        cursor.execute("SELECT " + ", ".join(map(ident, names)) + " FROM "
                       + qualified(table) + " ORDER BY " + ident(names[0]) + ";")
        catalogue_data[table] = [tuple(row) for row in cursor.fetchall()]
        if not catalogue_data[table]:
            raise ExportError("The " + table + " catalogue is empty.")
    return dict(columns=columns, indexes=indexes, checks=checks,
                foreign_keys=foreign_keys, sequences=sequences,
                modules=modules, catalogue_data=catalogue_data)


def group(items, key):
    grouped = defaultdict(list)
    for item in items:
        grouped[key(item)].append(item)
    return grouped.values()


def render(snapshot):
    statements = []
    for sequence in snapshot["sequences"]:
        if sequence["type_name"] not in {"int", "bigint", "smallint", "tinyint"}:
            raise ExportError("Unsupported sequence type.")
        cache = "NO CACHE" if not sequence["is_cached"] else (
            "CACHE " + str(sequence["cache_size"]) if sequence["cache_size"] else "CACHE")
        statements.append(
            f"CREATE SEQUENCE {qualified(sequence['name'])} AS {sequence['type_name']}\n"
            f"START WITH {sequence['start_value']} INCREMENT BY {sequence['increment_value']}\n"
            f"MINVALUE {sequence['minimum_value']} MAXVALUE {sequence['maximum_value']} "
            + ("CYCLE " if sequence["is_cycling"] else "NO CYCLE ") + cache + ";")
    for table_columns in group(snapshot["columns"], lambda c: c["table_name"]):
        declarations = []
        for c in table_columns:
            declaration = ident(c["name"]) + " " + sql_type(c)
            if c["collation_name"]:
                declaration += " COLLATE " + ident(c["collation_name"])
            if c["identity_seed"] is not None:
                declaration += f" IDENTITY({c['identity_seed']},{c['identity_increment']})"
            declaration += " NULL" if c["is_nullable"] else " NOT NULL"
            if c["default_definition"]:
                declaration += " CONSTRAINT " + ident(c["default_name"]) + " DEFAULT " + c["default_definition"]
            declarations.append(declaration)
        statements.append("CREATE TABLE " + qualified(table_columns[0]["table_name"])
                          + " (\n    " + ",\n    ".join(declarations) + "\n);")
    for index_columns in group(snapshot["indexes"], lambda i: (i["table_name"], i["index_id"])):
        i = index_columns[0]
        if i["type_desc"] not in {"CLUSTERED", "NONCLUSTERED"} or i["is_disabled"] or i["is_hypothetical"]:
            raise ExportError("An index needs a separate export.")
        keys = sorted((c for c in index_columns if c["key_ordinal"] > 0), key=lambda c: c["key_ordinal"])
        key_sql = ", ".join(ident(c["column_name"]) + (" DESC" if c["is_descending_key"] else " ASC") for c in keys)
        if not keys:
            raise ExportError("An index has no supported key columns.")
        if i["is_primary_key"] or i["is_unique_constraint"]:
            sql = ("ALTER TABLE " + qualified(i["table_name"]) + " ADD CONSTRAINT " + ident(i["name"])
                   + (" PRIMARY KEY " if i["is_primary_key"] else " UNIQUE ") + i["type_desc"] + " (" + key_sql + ");")
        else:
            sql = ("CREATE " + ("UNIQUE " if i["is_unique"] else "") + i["type_desc"]
                   + " INDEX " + ident(i["name"]) + " ON " + qualified(i["table_name"]) + " (" + key_sql + ")")
            included = [ident(c["column_name"]) for c in index_columns if c["is_included_column"]]
            if included:
                sql += " INCLUDE (" + ", ".join(included) + ")"
            if i["filter_definition"]:
                sql += " WHERE " + i["filter_definition"]
            sql += ";"
        statements.append(sql)
    for check in snapshot["checks"]:
        if check["is_disabled"] or check["is_not_trusted"] or check["is_not_for_replication"]:
            raise ExportError("A check constraint needs review before export.")
        statements.append("ALTER TABLE " + qualified(check["table_name"]) + " WITH CHECK ADD CONSTRAINT "
                          + ident(check["name"]) + " CHECK " + check["definition"] + ";")
    for fk_columns in group(snapshot["foreign_keys"], lambda f: f["name"]):
        f = fk_columns[0]
        if f["ref_schema"] != "CW2" or f["ref_table"] not in TABLES:
            raise ExportError("An external foreign key needs a separate export.")
        if f["is_disabled"] or f["is_not_trusted"] or f["is_not_for_replication"]:
            raise ExportError("A foreign key needs review before export.")
        statements.append("ALTER TABLE " + qualified(f["table_name"]) + " WITH CHECK ADD CONSTRAINT "
                          + ident(f["name"]) + " FOREIGN KEY ("
                          + ", ".join(ident(c["column_name"]) for c in fk_columns) + ") REFERENCES "
                          + qualified(f["ref_table"]) + " ("
                          + ", ".join(ident(c["ref_column"]) for c in fk_columns) + ") ON DELETE "
                          + f["delete_action"].replace("_", " ") + " ON UPDATE "
                          + f["update_action"].replace("_", " ") + ";")
    for table, data in snapshot["catalogue_data"].items():
        if table not in CATALOGUES:
            raise ExportError("Only public catalogue rows may be exported.")
        for values in data:
            if len(values) != len(CATALOGUES[table]):
                raise ExportError("A catalogue row has the wrong number of values.")
            statements.append("INSERT INTO " + qualified(table) + " ("
                              + ", ".join(map(ident, CATALOGUES[table])) + ") VALUES ("
                              + ", ".join(literal(v) for v in values) + ");")
    # Stored definitions need their own compilation batch; dynamic EXEC keeps
    # them inside the one guarded transaction without introducing GO batches.
    for module in snapshot["modules"]:
        definition = re.sub(r"(?im)^(\s*)ALTER\s+(PROC(?:EDURE)?|VIEW|TRIGGER)\b",
                            r"\1CREATE OR ALTER \2", module["definition"], count=1)
        statements.append("EXEC sys.sp_executesql " + literal(definition) + ";")
    return """-- Fresh-install CW2 schema and public catalogue data.
-- Generated from the working database; contains NO profile/preference/log rows.
-- Create a separate, empty ProfileServiceDB_New database and select it in SSMS.
-- Do NOT execute against the existing coursework database. No DROP statements.
-- All setup runs as one guarded transaction. Sequence starts fresh because no
-- existing user IDs are copied. SQL logins and permissions are provisioned separately.
SET NOCOUNT ON;
SET XACT_ABORT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
BEGIN TRY
    IF DB_NAME() <> N'ProfileServiceDB_New'
        THROW 51000, 'Select the empty ProfileServiceDB_New database first.', 1;
    BEGIN TRANSACTION;
    IF EXISTS (SELECT 1 FROM sys.objects WHERE schema_id = SCHEMA_ID(N'CW2') AND is_ms_shipped = 0)
        THROW 51001, 'CW2 objects already exist. Nothing has been replaced.', 1;
    IF SCHEMA_ID(N'CW2') IS NULL
        EXEC(N'CREATE SCHEMA [CW2] AUTHORIZATION [dbo];');
""" + "\n\n".join("    EXEC sys.sp_executesql " + literal(s) + ";" for s in statements) + """
    COMMIT TRANSACTION;
    PRINT 'CW2 setup complete. Create profiles through the authenticated API.';
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
"""


def write_output(destination, text):
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="\n",
                                         dir=destination.parent, suffix=".tmp", delete=False) as handle:
            pending = Path(handle.name)
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(pending, destination)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", default="localhost", help="Windows SQL Server instance (default: localhost)")
    args = parser.parse_args()
    destination = Path(__file__).resolve().parent / "sql" / "00_current_cw2.sql"
    connection = None
    try:
        import pyodbc
        server = "{" + args.server.replace("}", "}}") + "}"
        connection = pyodbc.connect(
            "DRIVER={ODBC Driver 18 for SQL Server};SERVER=" + server + ";"
            "DATABASE=ProfileServiceDB_New;Trusted_Connection=yes;"
            "Encrypt=yes;TrustServerCertificate=yes;", timeout=5, autocommit=False)
        snapshot = read_snapshot(connection.cursor())
        content = render(snapshot)
        # End the read-only transaction before writing the local file.
        connection.rollback()
        write_output(destination, content)
        print("Export complete: sql/00_current_cw2.sql")
        print("7 tables, catalogue data, indexes, constraints, sequence and 6 stored objects.")
        print("No profiles, saved preferences, logs, passwords or SQL logins were exported.")
        print("Your existing database was not changed. Do not run the generated SQL on it.")
        return 0
    except ExportError as error:
        print("Export stopped:", error)
        return 1
    except ImportError:
        print("pyodbc is missing. Run this helper using your project's .venv Python.")
        return 1
    except Exception as error:
        # Do not echo database exception text, server configuration or SQL text.
        print("Export failed (" + type(error).__name__ + "). No database changes were made.")
        print("Check SQL Server is running and use the database owner's Windows account.")
        return 1
    finally:
        if connection is not None:
            try:
                connection.rollback()
            finally:
                connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
