import sqlite3

DATABASE = "neural_retail.db"

with sqlite3.connect(DATABASE) as conn:
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    tables = [row[0] for row in cur.fetchall()]

    print("\nDatabase file:", DATABASE)
    print("Tables:", tables)

    for table in tables:
        print(f"\n--- {table} ---")
        cur.execute(f"PRAGMA table_info({table});")
        cols = [row[1] for row in cur.fetchall()]
        print("Columns:", cols)
        cur.execute(f"SELECT * FROM {table} LIMIT 10;")
        rows = cur.fetchall()
        if rows:
            for row in rows:
                print(row)
        else:
            print("(no rows)")
