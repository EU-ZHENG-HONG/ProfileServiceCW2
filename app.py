from connexion import FlaskApp

app = FlaskApp(__name__, specification_dir=".")

app.add_api(
    "openapi.yaml",
    strict_validation=True,
    validate_responses=True,
)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)