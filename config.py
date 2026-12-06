# config.py - settings come from environment variables or an optional local .env file.
# No password or secret key is written in the source code.
import os
import sys
import secrets
import getpass
import mysql.connector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_env_file():
    """Read KEY=value lines from .env (git-ignored) into the environment. Missing file is fine."""
    try:
        with open(os.path.join(BASE_DIR, ".env"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    except OSError:
        pass


_load_env_file()

# A fixed SECRET_KEY keeps people logged in across restarts. Without one, a random key is made
# for this run only (sessions end when the server restarts).
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "root")
DB_NAME = os.environ.get("DB_NAME", "lockerlog")
DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

BACKUP_DIR = os.path.join(BASE_DIR, "backups")      # JSON backups (object serialization)
EXPORT_DIR = os.path.join(BASE_DIR, "exports")      # CSV and text files written by the system


def _connection_settings(password):
    """Connection settings. DB_SSL_CA (path to a CA certificate file) is needed by most cloud MySQL hosts."""
    settings = dict(host=DB_HOST, port=DB_PORT, user=DB_USER, password=password)
    ca = os.environ.get("DB_SSL_CA")
    if ca:
        settings["ssl_ca"] = ca if os.path.isabs(ca) else os.path.join(BASE_DIR, ca)
    return settings


def _db_password():
    """DB_PASSWORD from the environment or .env. On a local terminal, if MySQL refuses it, ask for it.
    The typed password is kept only in memory for this run, never written to a file.
    On a hosting service (no terminal) nothing is asked: the password is used as given."""
    password = os.environ.get("DB_PASSWORD", "")
    if not sys.stdin or not sys.stdin.isatty():
        return password
    for _ in range(4):
        try:
            mysql.connector.connect(**_connection_settings(password)).close()
            os.environ["DB_PASSWORD"] = password      # so the debug reloader does not ask again
            return password
        except mysql.connector.Error as e:
            if e.errno != 1045:          # not "Access denied" (e.g. server not running)
                raise
            password = getpass.getpass(f"MySQL password for {DB_USER}@{DB_HOST}: ")
    raise SystemExit("Too many wrong MySQL passwords.")


DB = dict(_connection_settings(_db_password()), database=DB_NAME)
