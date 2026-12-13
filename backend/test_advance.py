import sqlite3
import time

conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Get treasury before
c.execute('SELECT treasury FROM countries WHERE id = 9')
before = c.fetchone()[0]
print(f'BEFORE: ${before:,.0f}')

# Get world_id for country 9
c.execute('SELECT world_id FROM countries WHERE id = 9')
world_id = c.fetchone()[0]

# Simulate advance_world - add infra income
c.execute('SELECT infra_type, level FROM country_infrastructures WHERE country_id = 9')
infras = c.fetchall()

total_added = 0
for infra_type, level in infras:
    # Calculate income: base_income * (1.2 ** (level - 1))
    base_income = {
        'agriculture': 20000, 'road_transit': 10000, 'solar_farm': 7000,
        'hydro_dam': 5000, 'nuclear_plant': 10000, 'uranium_mine': 20000,
        'ammo_factory': 3000, 'military_equipment_factory': 8000,
        'oil_refinery': 3000, 'gold_mine': 5000, 'diamond_mine': 2500,
        'game_company': 4000, 'electronics_factory': 6000,
        'ai_company': 15000, 'ai_research_center': 30000, 'data_center': 20000,
    }.get(infra_type, 0)
    income = int(base_income * (1.2 ** (level - 1)))
    total_added += income
    print(f'  {infra_type} Lv.{level}: +${income:,}')

print(f'\nTotal to add: ${total_added:,}')

# Add to treasury
c.execute('UPDATE countries SET treasury = treasury + ? WHERE id = 9', (total_added,))
conn.commit()

# Get treasury after
c.execute('SELECT treasury FROM countries WHERE id = 9')
after = c.fetchone()[0]
print(f'AFTER: ${after:,.0f}')
print(f'Difference: ${after - before:,}')

conn.close()
