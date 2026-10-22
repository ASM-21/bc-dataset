"""Run examples/top_hp.sql on samples/en/unit_form_stats.csv with DuckDB."""
from pathlib import Path

import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE unit_form_stats AS SELECT * FROM 'samples/en/unit_form_stats.csv'")
for row in con.execute(Path("examples/top_hp.sql").read_text()).fetchall():
    print(*row)
