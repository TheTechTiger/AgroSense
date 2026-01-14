import datetime
from flask import jsonify, redirect, request, send_from_directory, render_template, Flask
import sqlite3
import os

def SQL_SetData(query, database="AgroSenseDB.db"):
    SQL_DB = sqlite3.connect(database)
    SQL_CURSOR = SQL_DB.cursor()
    SQL_CURSOR.execute(query)
    SQL_DB.commit()
    SQL_DB.close()

def SQL_Get_ASSOC_DATA(query, database="AgroSenseDB.db"):
    SQL_DB = sqlite3.connect(database)
    SQL_CURSOR = SQL_DB.cursor()
    SQL_CURSOR.execute(query)
    results = SQL_CURSOR.fetchall()
    results = [dict(zip([desc[0] for desc in SQL_CURSOR.description], row)) for row in results]
    SQL_DB.close()
    return results

# flask run --debug -h 0.0.0.0 -p 80
app = Flask("AgroSense")

@app.route("/<path:path>")
def root(path):
    if path.endswith(".html"):
        return render_template(path)
    else:
        return send_from_directory("./", path)

@app.route("/")
def index():
    return redirect("/login")
    return render_template("index.html")

@app.route("/login")    
def login():
    return render_template("login.html")

@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/irrigation")
def irrigation():
    return render_template("irrigation.html")

<<<<<<< Updated upstream
@app.route("/auto-irrigation")
def auto_irrigation():
    return render_template("auto-irrigation.html")
=======
@app.route("/manual-irrigation") 
def manual_irrigation():
    return render_template("manual-irrigation.html")

@app.route("/periodic-irrigation")
def periodic_irrigation():
    return render_template("periodic-irrigation.html")

@app.route("/sensor-triggered-irrigation")
def sensor_triggered_irrigation():
    return render_template("sensor-triggered-irrigation.html")
>>>>>>> Stashed changes

@app.route("/Get_ESPdata", methods=["GET"])
def get_unique_entries(database="AgroSenseDB.db"):
    rows = SQL_Get_ASSOC_DATA(
        "SELECT temperature, humidity, entry_timestamp FROM esp_entries ORDER BY entry_timestamp",
        database=database
    )
    output = []
    seen_temps = set()
    seen_humids = set()
    for row in rows:
        temp = row["temperature"]
        humid = row["humidity"]
    if temp not in seen_temps or humid not in seen_humids:
            output.append(row)
            seen_temps.add(temp)
            seen_humids.add(humid)
    while len(output) < 24 and output:
        output.append(output[-1])
    ESP_Last_Scene = SQL_Get_ASSOC_DATA("SELECT * FROM esp_entries ORDER BY entry_timestamp DESC LIMIT 1")[0]
    data = {"graph": output, "ESP_Last_Scene": ESP_Last_Scene}
    return data

@app.route("/SetTempHum", methods=["POST"])
def receive_data():
    global latest_data
    latest_data = request.get_json()
    # insert if unique else update datetime stamp
    SQL_SetData(
        f"INSERT INTO esp_entries (temperature, humidity, entry_timestamp, relay) "
        f"VALUES ({latest_data['temperature']}, {latest_data['humidity']}, "
        f"'{latest_data['timestamp']}', {latest_data['relay']})"
    )
    rows = SQL_Get_ASSOC_DATA("SELECT start_time, end_time FROM irrigation_rules ORDER BY rule_id DESC LIMIT 1")
    if rows:
        start = rows[0]["start_time"]
        end = rows[0]["end_time"]
        return jsonify({
            "start": f"{start}Z",
            "end": f"{end}Z"
        })
    else:
        return jsonify({
            "start": "1997-01-01T00:00:00Z",
            "end": "1997-01-01T00:00:00Z"
        })

@app.route("/runIrrigationNow", methods=["POST"])
def start_irrigation():
    minutes = request.form["minutes"]
    start = datetime.datetime.now()
    end = start + datetime.timedelta(minutes=int(minutes))
    SQL_SetData(f"INSERT INTO irrigation_rules (start_time, end_time) VALUES ('{start.strftime('%Y-%m-%dT%H:%M:%S')}', '{end.strftime('%Y-%m-%dT%H:%M:%S')}')")
    return redirect("/irrigation")

if __name__ == "__main__":
    os.startfile("http://localhost:82/")
    app.run(debug=True, host="0.0.0.0", port=82)