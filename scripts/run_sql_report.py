import sqlite3
from pathlib import Path
import re


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "db" / "svl_constructions.db"
SQL_PATH = PROJECT_ROOT / "sql" / "business_analysis.sql"


def print_table(cursor, rows):
    if not rows:
        print("(no rows)")
        return

    headers = [column[0] for column in cursor.description]
    formatted_rows = [[("" if value is None else str(value)) for value in row] for row in rows]
    widths = [
        max(len(headers[index]), *(len(row[index]) for row in formatted_rows))
        for index in range(len(headers))
    ]

    print(" | ".join(headers[index].ljust(widths[index]) for index in range(len(headers))))
    print("-+-".join("-" * width for width in widths))
    for row in formatted_rows:
        print(" | ".join(row[index].ljust(widths[index]) for index in range(len(headers))))


def main():
    sql_text = SQL_PATH.read_text(encoding="utf-8")
    query_blocks = re.split(r"(?=-- QUERY \d+:)", sql_text.strip())

    with sqlite3.connect(DB_PATH) as connection:
        for block in query_blocks:
            block = block.strip()
            if not block:
                continue

            heading = block.splitlines()[0].removeprefix("-- ").strip()
            sql = "\n".join(block.splitlines()[1:])
            cursor = connection.execute(sql)
            print(f"\n{heading}")
            print_table(cursor, cursor.fetchall())


if __name__ == "__main__":
    main()
