from flask import jsonify, redirect, request, send_from_directory, render_template, session, Flask
import os
from database import *

# flask run --debug -h 0.0.0.0 -p 80
app = Flask("AgroSense")
app.secret_key = os.environ.get("SECRET_KEY", ".--secret-key--..")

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

@app.route("/manual-irrigation")
def manual_irrigation():
    if "userID" not in session:
        return redirect("/login")
    if request.method == "POST":
        str = ""
        for key, value in request.form.items():
            str += f"{key}: {value}<br>"
        return f"Irrigation Rule Saved Successfully!\nrecived values: {str}"
    return render_template("manual-irrigation.html")

@app.route("/periodic-irrigation")
def periodic_irrigation():
    if "userID" not in session:
        return redirect("/login")
    if request.method == "POST":
        str = ""
        for key, value in request.form.items():
            str += f"{key}: {value}<br>"
        return f"Irrigation Rule Saved Successfully!\nrecived values: {str}"
    return render_template("periodic-irrigation.html")

@app.route("/sensor-triggered-irrigation", methods=["GET", "POST"])
def sensor_triggered_irrigation():
    if "userID" not in session:
        return redirect("/login")
    if request.method == "POST":
        str = ""
        for key, value in request.form.items():
            str += f"{key}: {value}<br>"
        return f"Irrigation Rule Saved Successfully!\nrecived values: {str}"
    return render_template("sensor-triggered-irrigation.html")

@app.route("/irrigation-rules")
def irrigation_rules():
    if "userID" not in session:
        return redirect("/login")
    return render_template("irrigation-rules.html")

@app.route("/chat")
def chat():
    if "userID" not in session:
        return redirect("/login")
    return render_template("chat.html")

@app.route("/Get_ESPdata", methods=["GET"])
def GetESP_Entries(database="AgroSenseDB.db"):
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    ESPid = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={session['userID']}")[0]["espID"]
    rows = SQL_Get_ASSOC_DATA(
        f"SELECT * FROM esp_logs WHERE espID='{ESPid}' ORDER BY entry_timestamp DESC LIMIT 24",
        database=database
    )
    output = []
    for row in rows:
        temp = row["temperature"]
        humid = row["humidity"]
        moisture = row["moisture"]
        water_level = row["water_level"]
        timestamp = row["entry_timestamp"]
        output.append({"temp": temp, "humid": humid, "moisture": moisture, "water_level": water_level, "timestamp": timestamp})
    ESP_Last_Scene = SQL_Get_ASSOC_DATA(f"SELECT lastActive FROM espDetails WHERE macADD='{ESPid}'")[0]["lastActive"]
    RelayLastStatus = SQL_Get_ASSOC_DATA(f"SELECT relay FROM esp_logs WHERE espID='{ESPid}' ORDER BY entry_timestamp DESC LIMIT 24")[0]["relay"]
    data = {"graph": output, "ESP_Last_Scene": ESP_Last_Scene, "RelayLastStatus": RelayLastStatus, "RecMoist": 50}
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
    try:
        data = request.get_json()
        if not data or "mac" not in data:
            print(data)
            return jsonify({"status": "error", "message": "Missing required field: mac"}), 400
        SQL_SetData(f"UPDATE espDetails SET lastActive=datetime('now', 'localtime') WHERE macADD='{data['mac']}'")
        if set(data.keys()) == {"mac"}:
            return jsonify({"status": "success"})
        prvDat = SQL_Get_ASSOC_DATA(f"SELECT temperature, humidity, relay, moisture, water_level FROM esp_logs WHERE espID='{data['mac']}' ORDER BY entry_timestamp DESC LIMIT 1")[0]

        for key in ["temperature", "humidity", "relay", "moisture", "water_level"]:
            if key in data:
                prvDat[key] = data[key]
        SQL_SetData(f"INSERT INTO esp_logs (espID, temperature, humidity, relay, moisture, water_level) VALUES ('{data['mac']}', {prvDat['temperature']}, {prvDat['humidity']}, {prvDat['relay']}, {prvDat['moisture']}, {prvDat['water_level']})")
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=82)

exit()