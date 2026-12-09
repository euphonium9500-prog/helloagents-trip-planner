"""Initialize the container database schema before accepting API requests."""

import os
import subprocess
import sys
from urllib.parse import quote


def main():
    password = quote(os.environ["DB_PASSWORD"], safe="")
    host = os.environ.get("DB_HOST", "mysql")
    os.environ["DATABASE_URL"] = (
        f"mysql+pymysql://trip_planner:{password}@{host}:3306/trip_planner?charset=utf8mb4"
    )
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    os.execv(sys.executable, [
        sys.executable, "-m", "uvicorn", "app.api.main:app",
        "--host", "0.0.0.0", "--port", "8000",
    ])


if __name__ == "__main__":
    main()
