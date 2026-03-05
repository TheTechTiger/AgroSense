import sqlite3

conn = sqlite3.connect("AgroSenseDB.db")
cursor = conn.cursor()

cursor.execute("""
UPDATE userDetails
SET espID='TEST_ESP'
WHERE id=1
""")

conn.commit()
conn.close()

print("ESP ID updated successfully")
