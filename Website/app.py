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
        print(user)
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
        timestamp = row["entry_timestamp"]
        output.append({"temp": temp, "humid": humid, "timestamp": timestamp})
    ESP_Last_Scene = SQL_Get_ASSOC_DATA(f"SELECT lastActive FROM espDetails WHERE macADD='{ESPid}'")[0]["lastActive"]
    data = {"graph": output, "ESP_Last_Scene": ESP_Last_Scene}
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
@app.route("/SetSensorData", methods=["POST"])
def receive_data():

    # Step 1: Get JSON data sent by ESP
    data = request.get_json()

    if not data or "mac" not in data:
        return jsonify({"error": "MAC address required"}), 400

    mac = data.get("mac")

    temperature = data.get("temp")
    humidity = data.get("humidity")
    moisture = data.get("moisture")
    water_level = data.get("water_level")
    battery = data.get("battery")
    relay = data.get("relay")

    # Step 2: Update espDetails.lastActive
    SQL_SetData(f"""
        UPDATE espDetails
        SET lastActive = CURRENT_TIMESTAMP
        WHERE macADD = '{mac}'
    """)

    # Step 3: Insert into esp_logs
    SQL_SetData(f"""
        INSERT INTO esp_logs
        (espID, temperature, humidity, moisture, water_level, battery, relay, entry_timestamp)
        VALUES
        (
            '{mac}',
            {temperature if temperature is not None else 'NULL'},
            {humidity if humidity is not None else 'NULL'},
            {moisture if moisture is not None else 'NULL'},
            {water_level if water_level is not None else 'NULL'},
            {battery if battery is not None else 'NULL'},
            {relay if relay is not None else 'NULL'},
            CURRENT_TIMESTAMP
        )
    """)

    # Step 4: Get active irrigation rules
    rules = SQL_Get_ASSOC_DATA(f"""
        SELECT id, ActiveEnd, Rule
        FROM irrigation_rules
        WHERE espID = '{mac}'
        AND CURRENT_TIMESTAMP BETWEEN ActiveStart AND ActiveEnd
    """)

    # Step 5: Format response
    response = []

    for rule in rules:
        response.append({
            "ruleid": rule["id"],
            "ActiveEnd": rule["ActiveEnd"],
            "rule": rule["Rule"]
        })

    # Step 6: Return rules to ESP
    return jsonify(response)

# ✅ ADD TEST ROUTE HERE (RIGHT BELOW SetSensorData)
@app.route("/TEST_SET_SENSOR")
def test_sensor():

    test_data = {
        "mac": "TEST_ESP",
        "temp": 25,
        "humidity": 60,
        "moisture": 40,
        "water_level": 80,
        "battery": 90,
        "relay": 0
    }

    with app.test_request_context(json=test_data):
        return receive_data()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=82)

exit()