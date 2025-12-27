from flask import redirect, send_from_directory, render_template, Flask
# flask run --debug -h 0.0.0.0 -p 80

app = Flask("AgriSense")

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

@app.route("/tab")
def tab():
    return render_template("tab.html")

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=82)