import sqlite3
import os
database="AgroSenseDB.db"

if not os.path.exists(database):
    with open("AgroSenseDB.db.sql", "r") as f:
        schema = f.read()
        f.close()
    SQL_DB = sqlite3.connect(database)
    SQL_CURSOR = SQL_DB.cursor()
    SQL_CURSOR.executescript(schema)
    SQL_DB.commit()
    SQL_DB.close()

def SQL_SetData(query, database=database):
    SQL_DB = sqlite3.connect(database)
    SQL_CURSOR = SQL_DB.cursor()
    SQL_CURSOR.execute(query)
    SQL_DB.commit()
    SQL_DB.close()

def SQL_Get_ASSOC_DATA(query, database=database):
    SQL_DB = sqlite3.connect(database)
    SQL_CURSOR = SQL_DB.cursor()
    SQL_CURSOR.execute(query)
    results = SQL_CURSOR.fetchall()
    results = [dict(zip([desc[0] for desc in SQL_CURSOR.description], row)) for row in results]
    SQL_DB.close()
    return results
