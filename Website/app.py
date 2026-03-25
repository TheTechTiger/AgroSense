from flask import jsonify, redirect, request, send_from_directory, render_template, session, Flask,Response,send_file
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

def get_readable_rules(UserID=None):
    try:
        ESPid = SQL_Get_ASSOC_DATA(f"SELECT espID FROM userDetails WHERE id={UserID}")[0]["espID"]
        data = SQL_Get_ASSOC_DATA(f"SELECT Rule FROM irrigation_rules WHERE espID='{ESPid}'")
        if not data or not data[0]["Rule"]:
            return []
        rules = json.loads(data[0]["Rule"])
        if isinstance(rules, dict):
            rules = [rules]
        day_map = ["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
        def format_time(t):
            t = str(t).zfill(6)
            return datetime.strptime(t, "%H%M%S").strftime("%I:%M %p")
        output = []
        for rule in rules:
            days = rule["days"]
            days_text = [day_map[d] for d in days]
            start = format_time(rule["start_time"])
            end = format_time(rule["end_time"])
            strict_text = "Strict" if rule["Strict"] else "Flexible"
            rules_text = f"{rule['rule_type'].capitalize()} on {', '.join(days_text)} from {start} to {end} ({strict_text})"
            output.append({
                "plan_name": rule["rule_name"],
                "start": start,
                "end": end,
                "rules": rules_text
            })
        return output
    except Exception as e:
        return {"error": str(e)}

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
    return render_template("dashboard.html", weather_data=Get_Weather(), irrigation_data= get_readable_rules(session["userID"]))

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
    return render_template("irrigation-rules.html", rules=rules, rules_data=get_readable_rules(session["userID"]))

@app.route("/chat")
def chat():
    if "userID" not in session:
        return redirect("/login")
    return render_template("chat.html")

@app.route("/api/chat", methods=["POST"])
def api_chat():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        data = request.get_json()
        chat_history = data.get("history", [])
        
        # Ensure we don't duplicate the latest message if it's already at the end of history
        user_message = data.get("message")
        if chat_history and chat_history[-1].get("text") != user_message:
            chat_history.append({"sender": "user", "text": user_message})

        # Fetch Farm Details
        farm_details = SQL_Get_ASSOC_DATA(f"SELECT * FROM farmDetails WHERE userID={session['userID']}")
        farm_info = "No specific farm details available."
        if farm_details:
            farm_info = json.dumps(farm_details[0])

        target_url = "https://api.groq.com/openai/v1/chat/completions"
        api_key = os.environ.get("GROQ_API") or os.environ.get("GROQ_API_KEY") 
        if not api_key:
            try:
                base_dir = os.path.dirname(os.path.abspath(__file__))
                env_path = os.path.join(base_dir, ".ENV")
                with open(env_path) as f:
                    for line in f:
                        if line.startswith("GROQ_API"):
                            api_key = line.strip().split("=", 1)[1].replace('"', '').replace("'", "")
            except Exception:
                pass
        
        if api_key:
            api_key = api_key.replace('"', '').replace("'", "")
        
        if not api_key:
            return jsonify({"error": "API key not configured."}), 500

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        system_prompt = f"""You are Krishimitra, an AI agricultural assistant for the AgroSense platform. 
Your goal is to assist farmers with their agricultural needs, analyze sensor data, and provide crop-specific advice.

Here are the details of the farmer's farm from the database:
{farm_info}

STRICT INSTRUCTIONS:
- You must strictly only answer questions related to agriculture, farming, crops, weather, and the farm details provided.
- If the user asks about anything unrelated to agriculture (like movies, programming, politics, general knowledge, etc.), politely decline and steer the conversation back to farming.
- Keep your answers concise, practical, and easy to understand.
- Format your response in simple text or markdown formatting when necessary. Do not include large headers.

EXAMPLES:
User: "What's the best time to water my crops?"
Krishimitra: "Based on your farm details and typical agricultural practices, the best time to water crops is early morning or late afternoon to minimize evaporation. Let me know if you need specific advice for your current crop!"

User: "Give me a recipe for chocolate cake"
Krishimitra: "I am Krishimitra, an agricultural assistant. I don't have information on recipes or cooking, but I can help you with crop management, soil health, or watering schedules. How can I assist with your farm today?"

User: "Write a python script"
Krishimitra: "I specialize in agriculture and farming guidance. I cannot help with programming or coding. Let me know if you need any assistance with your crops!"
"""

        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        for msg in chat_history:
            role = "user" if msg["sender"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["text"]})

        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": messages,
            "temperature": 0.5,
            "max_tokens": 1024
        }    

        response = requests.post(target_url, headers=headers, json=payload, timeout=15)
        response_data = response.json()

        if response.status_code == 200:
            reply = response_data['choices'][0]['message']['content']
            return jsonify({"reply": reply})
        else:
            err_msg = response_data.get('error', {}).get('message', "Failed to get response")
            return jsonify({"error": err_msg}), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/chats", methods=["GET"])
def get_user_chats():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    chats = SQL_Get_ASSOC_DATA(f"SELECT id, chatData FROM chats WHERE userID={session['userID']}")
    result = {}
    if chats:
        for row in chats:
            try:
                result[row["id"]] = json.loads(row["chatData"])
            except:
                pass
    return jsonify(result)

@app.route("/api/chat/sync", methods=["POST"])
def sync_chat():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.get_json()
    chat_id = data.get("chat_id")
    chat_data = data.get("chat_data")
    
    if not chat_id or not chat_data:
        return jsonify({"error": "Missing parameters"}), 400
        
    chat_data_json = json.dumps(chat_data).replace("'", "''")
    
    SQL_SetData(f"INSERT OR REPLACE INTO chats (id, userID, chatData) VALUES ('{chat_id}', {session['userID']}, '{chat_data_json}')")
    
    return jsonify({"success": True})

@app.route("/api/chat/<chat_id>", methods=["DELETE"])
def delete_chat(chat_id):
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    SQL_SetData(f"DELETE FROM chats WHERE id='{chat_id}' AND userID={session['userID']}")
    return jsonify({"success": True})

@app.route("/getRules", methods=["GET"])
def get_readable_rules():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        ESPid = SQL_Get_ASSOC_DATA(
            f"SELECT espID FROM userDetails WHERE id={session['userID']}"
        )[0]["espID"]

        data = SQL_Get_ASSOC_DATA(
            f"SELECT Rule FROM irrigation_rules WHERE espID='{ESPid}'"
        )

        if not data or not data[0]["Rule"]:
            return jsonify([])

        rules = json.loads(data[0]["Rule"])


        if isinstance(rules, dict):
            rules = [rules]
        day_map = ["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]

        def format_time(t):
            t = str(t).zfill(6)
            return datetime.strptime(t, "%H%M%S").strftime("%I:%M %p")

        output = []

        for rule in rules:
            days = rule["days"]

            days_text = [day_map[d] for d in days]

            start = format_time(rule["start_time"])
            end = format_time(rule["end_time"])

            strict_text = "Strict" if rule["Strict"] else "Flexible"

            rules_text = f"{rule['rule_type'].capitalize()} on {', '.join(days_text)} from {start} to {end} ({strict_text})"

            output.append({
                "plan_name": rule["rule_name"],
                "start": start,
                "end": end,
                "rules": rules_text
            })

        return jsonify(output)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# API_KEY = "7b7df640cfdd61d7fbe4a12e1b06cf51"

@app.route("/Get_Weather", methods=["GET"])
def Get_Weather():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        API_KEY = "7b7df640cfdd61d7fbe4a12e1b06cf51"
        if not API_KEY:
            return jsonify({"error": "API key not configured"}), 500
        result = SQL_Get_ASSOC_DATA(f"SELECT location FROM farmDetails WHERE userID={session['userID']}")

        if not result or not result[0].get("location"):
            return jsonify({"error": "Farm location not found"}), 404

        location = result[0]["location"]

        if "," not in location:
            return jsonify({"error": "Invalid location format"}), 400

        lat, lon = [x.strip() for x in location.split(",")]

        try:
            lat = float(lat)
            lon = float(lon)
        except ValueError:
            return jsonify({"error": "Invalid latitude/longitude"}), 400

        url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"

        response = requests.get(url, timeout=5)
        data = response.json()

        if str(data.get("cod")) != "200":
            return jsonify({"error": data.get("message", "Weather API error")}), 400

        from collections import defaultdict
        temp_data = defaultdict(list)
        wind_data = defaultdict(list)
        rain_data = defaultdict(list)

        for item in data["list"]:
            date = item["dt_txt"].split(" ")[0]
            temp_data[date].append(item["main"]["temp"])
            wind_data[date].append(item["wind"]["speed"])
            rain_data[date].append(item.get("rain", {}).get("3h", 0))
        dates = list(temp_data.keys())[:5]

        temperature = [sum(temp_data[d]) / len(temp_data[d]) for d in dates]
        wind = [sum(wind_data[d]) / len(wind_data[d]) for d in dates]
        precipitation = [sum(rain_data[d]) for d in dates]


        weather_data = {
            "temperature": {
                "label": "Temperature",
                "unit": "°C",
                "icon": "🌡️",
                "daily": temperature
            },
            "precipitation": {
                "label": "Precipitation",
                "unit": "mm",
                "icon": "🌧️",
                "daily": precipitation
            },
            "wind": {
                "label": "Wind Speed",
                "unit": "m/s",
                "icon": "💨",
                "daily": wind
            }
        }

        return weather_data

    except requests.exceptions.Timeout:
        return jsonify({"error": "Weather API timeout"}), 504

    except requests.exceptions.RequestException:
        return jsonify({"error": "Failed to connect to Weather API"}), 502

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


@app.route("/profilePic", methods=["GET", "POST", "DELETE"])
def profile_pic():
    if "userID" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    user_id = session["userID"]

    if request.method == "POST":
        if "file" not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files["file"]

        if file.filename == "":
            return jsonify({"error": "Empty filename"}), 400

        if not file.filename.lower().endswith((".png", ".jpg", ".jpeg",".webp")):
            return jsonify({"error": "Invalid file type"}), 400

        image_bytes = file.read()

        SQL_SetData("UPDATE userDetails SET profilePic=? WHERE id=?",(image_bytes, user_id))

        return jsonify({"status": "uploaded"})


    elif request.method == "GET":
        data = SQL_Get_ASSOC_DATA("SELECT profilePic FROM userDetails WHERE id=?",(user_id,))

        image = data[0]["profilePic"]

        if image is None:
    
            return send_from_directory(os.path.join(os.path.dirname(__file__), "assets", "img"), "pfp.png")

        
        return Response(image, mimetype="image/png")
    elif request.method == "DELETE":
        SQL_SetData(
            "UPDATE userDetails SET profilePic=NULL WHERE id=?",
            (user_id,)
        )

        return jsonify({"status": "deleted"})
    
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
    print(rules)
    if rules:
        return jsonify({
            "status": "success",
            "rules": rules
            }), 200
    else:
        return jsonify({
            "status": "success",
            "rules": []
            }), 200
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=82)

exit()