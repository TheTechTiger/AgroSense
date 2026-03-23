from flask import jsonify, redirect, request, send_from_directory, render_template, session, Flask
import os, json
from database import *
from datetime import datetime,timedelta
import requests

# flask run --debug -h 0.0.0.0 -p 80
app = Flask("AgroSense")
app.secret_key = os.environ.get("SECRET_KEY", ".--secret-key--..")

if os.path.exists(".env"):
    with open(".env") as f:
        for line in f:
            if "=" in line:
                key, value = line.strip().split("=", 1)
                os.environ[key] = value

# WEB ROUTES
@app.context_processor
def inject_globals():
    if "userID" not in session:
        return dict()
    profile_data = SQL_Get_ASSOC_DATA(f"SELECT userName, emailId, profilePic FROM userDetails WHERE id={session.get('userID', -1)}")[0]
    profile_data["profilePic"] = imageBytesToSrc(profile_data["profilePic"]) if profile_data["profilePic"] else "assets/img/pfp.png"
    notifications = SQL_Get_ASSOC_DATA(f"SELECT * FROM notifications WHERE userID={session.get('userID', -1)} ORDER BY dateTime LIMIT 5")
    return dict(profile_data=profile_data, notifications=notifications)

@app.route("/dashDebug")
def dashDebug():
    if "userID" not in session:
        return redirect("/login")
    return render_template("dashboard Backup.html")

@app.route("/assets/<path:filename>")
def serve_static(filename):
    return send_from_directory("assets", filename)

@app.route("/")
def index():
    return redirect("/dashboard")

@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/ContactUs")
def contact():
    return render_template("contact.html")

@app.route("/FAQ")
def faq():
    return render_template("faq.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = SQL_Get_ASSOC_DATA(f"SELECT * FROM userDetails WHERE emailId='{username}'")
        if user and user[0]["password"] == password:
            session["userID"] = user[0]["id"]
            return redirect("/dashboard")
        else:
            return "Invalid credentials", 401
    if "userID" in session:
        session.pop("userID")
        session.clear()
    return render_template("login.html")

# WEB ROUTES - AUTHENTICATED
@app.route("/dashboard")
def dashboard():
    if "userID" not in session:
        return redirect("/login")
    return render_template("dashboard.html")

@app.route("/auto-irrigation")
def auto_irrigation():
    if "userID" not in session:
        return redirect("/login")
    return render_template("auto-irrigation.html")

@app.route("/manual-irrigation", methods=["GET", "POST"])
def manual_irrigation():
    if "userID" not in session:
        return redirect("/login")
    if request.method == "POST":
        duration = int(request.form.get("duration", 30))
        from datetime import datetime, timedelta
        now = datetime.now()
        end = now + timedelta(seconds=duration)
        curr_day = (now.weekday() + 1) % 7
        rule_dict = {
            "rule_name": request.form.get("planName", "Manual Watering"),
            "rule_type": "periodic",
            "days": [curr_day],
            "start_time": now.strftime("%H%M%S"),
            "end_time": end.strftime("%H%M%S"),
            "Strict": False
        }
        import json
        rule_json = json.dumps(rule_dict).replace("'", "''")
        user_info = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={session['userID']}")
        espID = user_info[0]["espID"] if user_info else 'XX:XX:XX:XX:XX:XX'
        SQL_SetData(f"INSERT INTO irrigation_rules (espID, ActiveStart, ActiveEnd, Rule) VALUES ('{espID}', datetime('now', 'localtime'), '{end.strftime('%Y-%m-%d %H:%M:%S')}', '{rule_json}')")
        return f"<script>alert('Irrigation started for {duration} seconds!'); window.location='/irrigation-rules';</script>"
    return render_template("manual-irrigation.html")

@app.route("/periodic-irrigation", methods=["GET", "POST"])
def periodic_irrigation():
    if "userID" not in session:
        return redirect("/login")
    if request.method == "POST":
        plan_name = request.form.get("planName", "Periodic Watering")
        frequency = request.form.get("frequency")
        days = []
        if frequency == "daily":
            days = [0,1,2,3,4,5,6]
        elif frequency == "mon-fri":
            days = [1,2,3,4,5]
        else:
            day_map = {"monday": 1, "tuesday": 2, "wednesday": 3, "thursday": 4, "friday": 5, "saturday": 6, "sunday": 0}
            for i in range(7):
                day_val = request.form.get(f"day{i}")
                if day_val in day_map:
                    days.append(day_map[day_val])
        start_time_str = request.form.get("start_time", "06:00")
        duration_min = int(request.form.get("duration", 30))
        sh, sm = map(int, start_time_str.split(':'))
        eh = sh + (sm + duration_min) // 60
        em = (sm + duration_min) % 60
        eh = eh % 24
        rule_dict = {
            "rule_name": plan_name,
            "rule_type": "periodic",
            "days": days,
            "start_time": f"{sh:02d}{sm:02d}00",
            "end_time": f"{eh:02d}{em:02d}00",
            "Strict": False
        }
        import json
        rule_json = json.dumps(rule_dict).replace("'", "''")
        user_info = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={session['userID']}")
        espID = user_info[0]["espID"] if user_info else 'XX:XX:XX:XX:XX:XX'
        SQL_SetData(f"INSERT INTO irrigation_rules (espID, ActiveStart, ActiveEnd, Rule) VALUES ('{espID}', datetime('now', 'localtime'), datetime('now', 'localtime', '+10 days'), '{rule_json}')")
        return redirect("/irrigation-rules")
    return render_template("periodic-irrigation.html")

@app.route("/sensor-triggered-irrigation", methods=["GET", "POST"])
def sensor_triggered_irrigation():
    if "userID" not in session:
        return redirect("/login")
    if request.method == "POST":
        plan_name = request.form.get("planName", "Sensor Watering")
        min_threshold = int(request.form.get("min_threshold", 30))
        max_threshold = int(request.form.get("max_threshold", 70))
        rule_dict = {
            "rule_name": plan_name,
            "rule_type": "moisture_based",
            "min": min_threshold,
            "max": max_threshold,
            "Strict": False
        }
        rule_json = json.dumps(rule_dict).replace("'", "''")
        user_info = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={session['userID']}")
        espID = user_info[0]["espID"] if user_info else 'XX:XX:XX:XX:XX:XX'
        SQL_SetData(f"INSERT INTO irrigation_rules (espID, ActiveStart, ActiveEnd, Rule) VALUES ('{espID}', datetime('now', 'localtime'), datetime('now', 'localtime', '+10 days'), '{rule_json}')")
        return redirect("/irrigation-rules")
    return render_template("sensor-triggered-irrigation.html")

@app.route("/irrigation-rules") 
def irrigation_rules():
    if "userID" not in session:
        return redirect("/login")
    espID = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={session['userID']}")[0]["espID"]
    rules = SQL_Get_ASSOC_DATA(f"SELECT * FROM irrigation_rules WHERE espID='{espID}' AND ActiveEnd > datetime('now', 'localtime') AND ActiveStart < datetime('now', 'localtime')")
    if not rules:
        rules = 0
    else:
        for rule in rules:
            rule["name"] = json.loads(rule["Rule"])["rule_name"]
    return render_template("irrigation-rules.html", rules=rules)

@app.route("/chat")
def chat():
    if "userID" not in session:
        return redirect("/login")
    return render_template("chat.html")

@app.route("/Get_Weather", methods=["GET"])
def Get_Weather():
    API_KEY = "7b7df640cfdd61d7fbe4a12e1b06cf51"
    city = request.args.get("city", "Pune")   

    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"

    try:
        response = requests.get(url)
        data = response.json()

        weather_data = {
            "city": data["name"],
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "weather": data["weather"][0]["main"],
            "description": data["weather"][0]["description"]
        }

        return jsonify(weather_data)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/Get_ESPdata", methods=["GET"])
def GetESP_Entries(database="AgroSenseDB.db"):
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        ESPid = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={session['userID']}")[0]["espID"]
    except:
        return jsonify({"error": "ESP ID not found"}), 500

    rows = SQL_Get_ASSOC_DATA(f"SELECT * FROM esp_logs WHERE espID='{ESPid}' ORDER BY entry_timestamp DESC",database=database)

    output = []

    if rows:
        try:
            latest_time = datetime.strptime(rows[0]["entry_timestamp"], "%Y-%m-%d %H:%M:%S")
        except:
            latest_time = datetime.now()

        for row in rows:
            try:
                row_time = datetime.strptime(row["entry_timestamp"], "%Y-%m-%d %H:%M:%S")
            except:
                continue

            if latest_time - row_time <= timedelta(hours=24):
                output.append({
                    "temp": row.get("temperature", 0),
                    "humid": row.get("humidity", 0),
                    "moisture": row.get("moisture", 0),
                    "water_level": row.get("water_level", 0),
                    "timestamp": row.get("entry_timestamp", "")
                })
            else:
                break

    try:
        ESP_Last_Scene = SQL_Get_ASSOC_DATA(f"SELECT lastActive FROM espDetails WHERE macADD='{ESPid}'")[0]["lastActive"]
    except:
        ESP_Last_Scene = None

    RelayLastStatus = SQL_Get_ASSOC_DATA(f"SELECT * FROM esp_logs WHERE espID='{ESPid}' ORDER BY entry_timestamp DESC LIMIT 1")
    RelayLastStatus = RelayLastStatus[0]["relay"] if RelayLastStatus else 0

    data = {
        "graph": output,
        "ESP_Last_Scene": ESP_Last_Scene,
        "RelayLastStatus": RelayLastStatus,
        "RecMoist": 50
    }

    return data


@app.route("/mark-notification-read", methods=["POST"])
def mark_notification_read():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    notification_id = request.form.get("notification_id")
    SQL_SetData(f"UPDATE notifications SET read=1 WHERE id={notification_id} AND userID={session['userID']}")
    return redirect("/dashboard")

@app.route("/profile")
def profile():
    if "userID" not in session:
        return redirect("/login")
    return render_template("profile.html")

# ESP ROUTES
@app.route("/heartBeat", methods=["POST"])
def receive_data():
    # try:
    data = request.get_json()
    if not data or "mac" not in data:
        print(data)
        return jsonify({"status": "error", "message": "Missing required field: mac"}), 400
    SQL_SetData(f"UPDATE espDetails SET lastActive=datetime('now', 'localtime') WHERE macADD='{data['mac']}'")

    prvDat = SQL_Get_ASSOC_DATA(f"SELECT temperature, humidity, relay, moisture, water_level, entry_timestamp FROM esp_logs WHERE espID='{data['mac']}' ORDER BY entry_timestamp DESC LIMIT 1")[0]
    update = False
    for key in data:
        if key=="mac": continue
        if float(data[key]) != float(prvDat[key]) and key=="relay":
            prvDat[key] = data[key]
            update = True
            print(f"Updated {key} to {data[key]}")
    if update:
        SQL_SetData(f"INSERT INTO esp_logs (espID, temperature, humidity, relay, moisture, water_level) VALUES ('{data['mac']}', {prvDat['temperature']}, {prvDat['humidity']}, {prvDat['relay']}, {prvDat['moisture']}, {prvDat['water_level']})")
    rules = SQL_Get_ASSOC_DATA(f"SELECT * FROM irrigation_rules WHERE espID='{data['mac']}' AND ActiveEnd > datetime('now', 'localtime') AND ActiveStart < datetime('now', 'localtime')")
    if rules:
        return "TRUE"
    else:
        return "FALSE"

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=82)

exit()