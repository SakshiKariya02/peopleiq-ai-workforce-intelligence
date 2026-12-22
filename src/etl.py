
from pathlib import Path
from getpass import getpass
import psycopg
from psycopg import sql

# Database configuration
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "peopleiq",
    "user": "postgres",
    "password": getpass("Enter PostgreSQL password: ")
}

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

TABLES = [
    "departments",
    "locations",
    "grades",
    "months",
    "employees",
    "workforce_monthly"
]


def run_etl():

    with psycopg.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cursor:

            # Prevent duplicate loads
            for table in TABLES:
                cursor.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}")
                    .format(sql.Identifier("public", table))
                )

                if cursor.fetchone()[0] > 0:
                    raise ValueError(
                        f"{table} already contains data."
                    )

            # Extract and load CSV files
            for table in TABLES:

                file_path = DATA_DIR / f"{table}.csv"

                print(f"Loading {table}...")

                query = sql.SQL(
                    "COPY {} FROM STDIN "
                    "WITH (FORMAT CSV, HEADER TRUE)"
                ).format(sql.Identifier("public", table))

                with file_path.open("rb") as file:
                    with cursor.copy(query) as copy:
                        while chunk := file.read(65536):
                            copy.write(chunk)

                # Verify inserted record count
                cursor.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}")
                    .format(sql.Identifier("public", table))
                )

                row_count = cursor.fetchone()[0]

                print(f"Loaded {row_count:,} records")

    print("\nData pipeline completed successfully!")


if __name__ == "__main__":
    run_etl()
