import sqlite3

conn = sqlite3.connect("AgroSenseDB.db")
cursor = conn.cursor()

print("\n--- ESP LOGS ---")
cursor.execute("SELECT * FROM esp_logs ORDER BY entry_timestamp DESC LIMIT 5")
for row in cursor.fetchall():
    print(row)


print("\n--- USER DETAILS ---")
cursor.execute("SELECT id, espID FROM userDetails")
for row in cursor.fetchall():
    print(row)


print("\n--- ESP DETAILS BEFORE FIX ---")
cursor.execute("SELECT * FROM espDetails")
rows = cursor.fetchall()
for row in rows:
    print(row)


# FIX: ensure TEST_ESP exists in espDetails
cursor.execute("""
INSERT OR IGNORE INTO espDetails (macADD, lastActive)
VALUES ('TEST_ESP', CURRENT_TIMESTAMP)
""")


print("\n--- ESP DETAILS AFTER FIX ---")
cursor.execute("SELECT * FROM espDetails")
for row in cursor.fetchall():
    print(row)


conn.commit()
conn.close()

print("\nFix complete.")
