import sqlite3

conn = sqlite3.connect('backend/data/database/iris.db')
cursor = conn.cursor()
print("EQUIPMENT:")
print(cursor.execute("SELECT equipment_id, status FROM equipment WHERE equipment_id = 'BF-BLWR-001'").fetchall())
print("ALERTS:")
print(cursor.execute("SELECT * FROM alerts WHERE equipment_id = 'BF-BLWR-001' ORDER BY timestamp DESC LIMIT 2").fetchall())
conn.close()
