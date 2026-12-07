# ProfileService CW2

Python REST API for the Trail App profile service, version **0.6.0**.
It stores profiles, preferred activities and privacy choices in SQL Server.
Swagger UI documents the API and allows requests to be executed.

- Author / GitHub: **Eu Zheng Hong / EU-ZHENG-HONG**
- Source: https://github.com/EU-ZHENG-HONG/ProfileServiceCW2
- Docker Hub image: **`euzhenghong/profileservice:0.6.0`**
- Image page: https://hub.docker.com/r/euzhenghong/profileservice
- Published digest: `sha256:04bd6773b69637911a19c2d02098f094e8ba1d8b74a41ac70057c7600430d1e3`

## Requirements

- Python 3.13 and Git for local Windows development.
- SQL Server (developed with SQL Server 2025), with database `ProfileServiceDB_New`.
- Microsoft ODBC Driver 18 for SQL Server on Windows.
- Docker Desktop with Linux containers for the Docker option.
- Internet access to the external coursework Authenticator.

The SQL Server database runs on the Windows host. The API image includes the
Linux ODBC driver, but does not contain a SQL Server instance or database backup.

## Get the source

```powershell
git clone https://github.com/EU-ZHENG-HONG/ProfileServiceCW2.git
cd ProfileServiceCW2
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-docker.txt
```

`requirements-docker.txt` pins the three direct application dependencies and is
also usable on Windows. `requirements.txt` records the original development
environment. Use an environment with these dependencies installed.

## Database setup on a fresh machine

**Keep an existing working database unchanged.** These instructions are for a
fresh installation, not an upgrade or restore over existing coursework data.

1. In SQL Server Management Studio, create an empty database named
   `ProfileServiceDB_New`.
2. Select that database and open `sql/00_current_cw2.sql`. Execute the complete
   file once. It creates the CW2 schema, seven tables, constraints, indexes,
   sequence, stored procedures, view, trigger and public catalogue rows.
3. The script refuses to run if CW2 objects already exist. It uses a guarded
   transaction and does not drop or overwrite existing tables.

The setup file is generated from the working project database using
`export_cw2_sql.py`. It includes the current nullable `Email` column and its
filtered unique index. It omits profile rows, saved preferences, log rows,
server logins and credentials. User ID and log ID generation starts afresh.
Create new profiles through the authenticated API after installation.

To regenerate the setup file on the original Windows development machine:

```powershell
.\.venv\Scripts\python.exe export_cw2_sql.py
```

The helper uses the database owner's Windows authentication and only reads the
database. It writes `sql/00_current_cw2.sql` locally. It deliberately stops if the
schema or stored objects differ from the expected CW2 design. For a named
instance, pass `--server 'localhost\YOUR_INSTANCE'`.

Other numbered SQL files record earlier migrations, preparation and checks.
Do not run every SQL file in order after a fresh installation. Files describing
delete tests can change test data. `00_current_cw2.sql` is the fresh setup source.

## Run locally on Windows

By default `db.py` connects to `localhost`, database `ProfileServiceDB_New`, using
the current Windows account. That account must have permission to use CW2.
Leave `SQLSERVER_USER` and `SQLSERVER_PASSWORD` unset for Windows authentication.

```powershell
.\.venv\Scripts\python.exe app.py
```

- Swagger UI: http://127.0.0.1:5000/ui/
- Health: http://127.0.0.1:5000/health

A healthy response is HTTP 200 with
`{"status":"ok","database":"connected"}`. `/health` queries the database;
a database connection failure returns HTTP 503. If port 5000 is occupied, stop
the previous API process before starting another copy.

## Authentication and administrator access

Except for `/health`, requests require HTTP Basic authentication. The API checks
the supplied email/password using the coursework Authenticator:

`POST https://web.socem.plymouth.ac.uk/COMP2001/auth/api/users`

The verified email identifies the caller's local profile. Authenticator passwords
are not stored in the profile database. Use the demonstration accounts supplied
with the coursework brief. In Swagger, select **Authorize**, enter the account's
email and password, select **Authorize** inside the dialog, then **Close**.
Refreshing Swagger may clear the authorization, so authorize again if needed.

New profiles receive the local `Member` role. Members can manage their own
profile and preferences. Administrator routes check the caller's role stored in
CW2; callers cannot assign themselves `Admin` through a request body.

For the coursework administrator demonstration, first create Tim's profile by
authorizing as Tim and calling `POST /profiles`. Then the trusted database owner
may execute `sql/12_set_demo_admin.sql` in SSMS. This is a local administrative
setup action; it promotes Tim's existing profile. A fresh database starts with
no administrator profile. The API does not hardcode Tim's email as an admin.

## Run the published image with Docker Desktop

SQL Server must accept SQL logins and listen on a TCP port reachable from Docker
Desktop. This project uses TCP **1433** and mixed SQL Server/Windows
authentication. On the Windows host, `host.docker.internal` is the hostname the
container uses to reach SQL Server. Container `localhost` refers to the container.

For a fresh environment, enable TCP/IP in SQL Server Configuration Manager,
configure the intended port, and restart the SQL Server service after saving
changes. Set up mixed authentication if SQL logins are not already supported.
See `LOGIN_STEPS.txt` for the existing project helper's prerequisites.

Before configuring the login, ensure `.env.docker` and `.env.docker.*.pending`
are ignored by Git. Run the following with the Windows account that owns the
database and can create SQL logins:

```powershell
.\.venv\Scripts\python.exe configure_docker_login.py
```

This creates a dedicated `profileservice_api` SQL login/user with permissions
on the CW2 schema and saves a generated password in private `.env.docker`.
The password is not printed. If the file already exists, keep it and use it;
the helper refuses to replace an existing login or credential file.
`docker.env.example` is a blank template, not a working credential file.

Pull and start the published image from the project directory:

```powershell
docker pull euzhenghong/profileservice:0.6.0
docker run -d --name profileservice-hub -p 127.0.0.1:5002:5000 --env-file .env.docker euzhenghong/profileservice:0.6.0
```

- Swagger UI: http://127.0.0.1:5002/ui/
- Health: http://127.0.0.1:5002/health
- Logs: `docker logs profileservice-hub`
- Stop / restart an existing container: `docker stop profileservice-hub` /
  `docker start profileservice-hub`.

Use `docker start` for a container already created with this name. The `run`
command is for creating it once. A successful image build or running Docker
Engine alone does not establish a working application/database connection.

To build the same application locally instead:

```powershell
docker build -t profileservice:0.6.0 .
docker run -d --name profileservice-api -p 127.0.0.1:5001:5000 --env-file .env.docker profileservice:0.6.0
```

That container uses http://127.0.0.1:5001/ui/ and
http://127.0.0.1:5001/health. The image uses a multi-stage build, runs the API as
a non-root user through Uvicorn, and checks `/health`. Its explicit COPY and
build-context allowlists exclude credential files.

## API operations

| Method | Path | Purpose / access |
| --- | --- | --- |
| GET | `/health` | API/database availability; public |
| GET | `/auth/check` | Verify supplied login |
| POST | `/profiles` | Create caller's profile |
| GET | `/profiles/me` | Read caller's profile |
| PATCH | `/profiles/me` | Change caller's username/location |
| DELETE | `/profiles/me` | Delete caller's profile and associated local data |
| GET | `/activities` | List activity choices |
| GET | `/privacy-categories` | List privacy categories |
| GET | `/privacy-levels` | List privacy levels |
| GET | `/profiles/me/preferences` | Read caller's saved choices |
| PUT | `/profiles/me/preferences` | Replace both lists of choices |
| DELETE | `/profiles/me/preferences` | Clear choices; keep profile |
| GET | `/admin/profiles` | List profiles; Admin only |
| GET | `/admin/profiles/{user_id}` | Read selected profile; Admin only |
| PATCH | `/admin/profiles/{user_id}` | Change selected username/location; Admin only |
| DELETE | `/admin/profiles/{user_id}` | Delete selected profile and related data; Admin only |
| GET | `/admin/profiles/{user_id}/preferences` | Read selected choices; Admin only |
| PUT | `/admin/profiles/{user_id}/preferences` | Replace selected choices; Admin only |
| DELETE | `/admin/profiles/{user_id}/preferences` | Clear selected choices; Admin only |

The administrator profile list supports `limit` (1–100, default 50) and `offset`
(0 or greater, default 0). Consult `openapi.yaml` for all schemas and responses.

Create a profile using only a display name:

```json
{"username": "Grace"}
```

The API supplies the verified email, generated UserID, `Not set` location and
`Member` role. PATCH accepts `username` and/or `location` only.

Example replacement preferences (use IDs returned by the catalogue endpoints):

```json
{
  "activity_ids": ["A01", "A02"],
  "privacy_settings": [
    {"category_id": "C01", "privacy_level_id": "P02"}
  ]
}
```

Both lists are required. Empty lists clear the choices. Duplicate activities,
duplicate category choices and unknown IDs are rejected. Validation occurs
before replacement, so a failed request keeps the previous saved choices.

Typical responses: `201` created, `200` read/updated, `204` deleted, `400` invalid
input, `401` authentication missing/invalid, `403` administrator role required,
`404` profile absent, `409` duplicate profile, `503` required service unavailable.
Swagger's **Server response** shows an executed result; **Example Value** is
documentation and does not prove that a request succeeded.

## Database and security notes

CW2 contains `USER`, `ACTIVITY`, `USER_ACTIVITY`, `PRIVACY_CATEGORY`,
`PRIVACY_LEVEL`, `USER_PRIVACY` and `USER_LOG`. `USER.Email` links profiles to
verified accounts. A filtered unique index prevents duplicate non-NULL emails
while preserving legacy rows without an email. The sequence generates IDs of
the form `P000000001`. An insert trigger records a profile creation snapshot.
Profile deletion explicitly removes linked choices and its log rows.

Requests use bound SQL parameters. Identity comes from verified authentication,
and administrator permission is checked before accessing selected profiles.
Preference replacements and profile deletion use transactions. Application
errors do not expose SQL exception details to API callers.

The local demo binds published ports to loopback. Production deployment would
need HTTPS, certificate validation, managed credentials, monitoring and a
review of database permissions. `SQLSERVER_TRUST_CERTIFICATE=yes` supports the
local development certificate; it is not a production certificate policy.
Never commit `.env.docker`, credential pending files or authorization headers.

Privacy choices are stored by this service. Enforcement of those choices by
other Trail App services, trail storage and activity statistics integration are
outside this implementation. The external Authenticator and host SQL Server
remain runtime dependencies.

## Verification recorded during development

Manual requests against the working SQL Server covered profile creation,
reading, updating and deletion; duplicate profile handling; saved preference
replacement/read/clear; rejecting an invalid activity ID while preserving
existing choices; missing/invalid authentication; and Member rejection from
administrator routes. With Tim provisioned as Admin, selected-profile read,
update and deletion succeeded.

Docker build, publication, pull and container execution were performed on the
Windows development PC. Creating Ada's profile through the pulled image
returned HTTP 201. These observations demonstrate the selected flows; they
do not claim every possible response or administrator preference operation was
manually tested. The SQL export helper's local checks are distinct from a
native SQL Server restore, which must be verified separately on a fresh instance.

## Main source files

- `app.py`, `openapi.yaml`: application entry and API contract.
- `api.py`, `auth.py`, `db.py`: health, external authentication and SQL connection.
- `profiles.py`, `preferences.py`, `admin_profiles.py`: API behavior and access checks.
- `Dockerfile`, `requirements-docker.txt`: container build.
- `configure_docker_login.py`, `docker.env.example`: local Docker database configuration.
- `export_cw2_sql.py`, `sql/00_current_cw2.sql`: read-only exporter and fresh SQL setup.

## Technical references

- Connexion security: https://connexion.readthedocs.io/en/stable/security.html
- Docker Desktop networking: https://docs.docker.com/desktop/features/networking/
- Microsoft ODBC installation: https://learn.microsoft.com/en-us/sql/connect/odbc/linux-mac/installing-the-microsoft-odbc-driver-for-sql-server
- SQL module metadata: https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/sys-sql-modules-transact-sql
- SQL sequence metadata: https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/sys-sequences-transact-sql
