import sqlite3
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Current state
c.execute('SELECT treasury FROM countries WHERE id = 9')
before = c.fetchone()[0]
print(f'BEFORE advance: treasury = ${before:,.0f}')

# Get daily income
c.execute('SELECT infra_type, level, daily_income FROM country_infrastructures WHERE country_id = 9')
infras = c.fetchall()
total_daily = sum(i[2] for i in infras)
print(f'Total daily income: ${total_daily:,.0f}')
for i in infras:
    print(f'  {i[0]}: level={i[1]}, income=${i[2]:,.0f}')

conn.close()
