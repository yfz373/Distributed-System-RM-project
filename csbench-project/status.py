import sqlite3
d = sqlite3.connect('/tmp/real.db')
print('now (UTC):', d.execute("select datetime('now')").fetchone()[0])
print('last events:')
for r in d.execute("select datetime(ts,'unixepoch'), kind, substr(info,1,110) from events order by ts desc limit 8"):
    print(r)
print('gemma states:', d.execute("select state, count(*) from jobs where model like '%gemma%' group by 1").fetchall())
