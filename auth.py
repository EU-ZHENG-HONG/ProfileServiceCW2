from getpass import getpass

import requests
from connexion.exceptions import ProblemException


AUTH_URL = (
    "https://web.socem.plymouth.ac.uk"
    "/COMP2001/auth/api/users"
)


def basic_auth(username, password, required_scopes=None):
    if not username or not password:
        return None

    email = username.strip().lower()

    try:
        response = requests.post(
            AUTH_URL,
            json={"email": email, "password": password},
            timeout=(5, 15),
            allow_redirects=False,
        )
        response.raise_for_status()
        reply = response.json()

    except (requests.RequestException, ValueError) as error:
        raise ProblemException(
            status=503,
            title="Authenticator unavailable",
        ) from error

    if response.status_code == 200:
        if reply == ["Verified", "True"]:
            return {"sub": email, "active": True}

        if reply == ["Verified", "False"]:
            return None

    raise ProblemException(
        status=503,
        title="Unexpected response from Authenticator",
    )


if __name__ == "__main__":
    email = input("Email: ")
    password = getpass("Password (hidden): ")

    try:
        user = basic_auth(email, password)
        print("Login successful" if user else "Login failed")

    except ProblemException:
        print("Authenticator unavailable. Try again later.")