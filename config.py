# config.py
import os
import getpass
import mysql.connector

SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-in-production")
DB_HOST, DB_USER, DB_NAME = "localhost", "root", "lockerlog"


PASSWORD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".db_password")


def _saved_password():
    try:
        with open(PASSWORD_FILE, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _db_password():
    """Find a working MySQL password, asking only if none is known yet.

    Order: DB_PASSWORD env var, then the local .db_password file, then a
    prompt. A password typed at the prompt that works is saved to
    .db_password (git-ignored), so later runs never ask again. It is also put
    in this process's environment so the Flask debug reloader reuses it.
    """
    password = os.environ.get("DB_PASSWORD") or _saved_password()
    typed = False
    for _ in range(4):
        try:
            mysql.connector.connect(host=DB_HOST, user=DB_USER, password=password).close()
            os.environ["DB_PASSWORD"] = password
            if typed:
                with open(PASSWORD_FILE, "w", encoding="utf-8") as f:
                    f.write(password)
            return password
        except mysql.connector.Error as e:
            if e.errno != 1045:          # not "Access denied" (e.g. server not running)
                raise
            password = getpass.getpass(f"MySQL password for {DB_USER}@{DB_HOST}: ")
            typed = True
    raise SystemExit("Too many wrong MySQL passwords.")


DB = dict(host=DB_HOST, user=DB_USER, password=_db_password(), database=DB_NAME)
