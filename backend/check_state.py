import sqlite3
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()
c.execute('SELECT id, name, treasury FROM countries WHERE id = 9')
row = c.fetchone()
print(f'Country 9 treasury: {row[2]:,.0f}')
c.execute('SELECT infra_type, level, daily_income FROM country_infrastructures WHERE country_id = 9')
infras = c.fetchall()
total = sum(i[2] for i in infras)
print(f'Total daily income: {total:,.0f}')
for i in infras:
    print(f'  {i[0]}: level={i[1]}, income={i[2]:,.0f}')
conn.close()
