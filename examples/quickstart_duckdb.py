import duckdb
sql = "SELECT enemy_id, hp, attack_1_damage, range FROM 'samples/en/enemy_stats.csv' ORDER BY hp DESC LIMIT 3"
print(duckdb.sql(sql).fetchall())
