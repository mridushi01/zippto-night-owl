import duckdb, re, os
os.makedirs('results', exist_ok=True)
con = duckdb.connect()
parts = re.split(r'^-- @(\w+)\n', open('analysis.sql').read(), flags=re.M)
con.execute(parts[0])
for name, sql in zip(parts[1::2], parts[2::2]):
    df = con.execute(sql).df()
    df.to_csv(f'results/{name}.csv', index=False)
    print(f'\n== {name}\n{df.to_string(index=False) if name!="weekly" else df.tail(20).to_string(index=False)}')
