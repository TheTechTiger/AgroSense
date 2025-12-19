from flask import send_from_directory, render_template, Flask
# flask run --debug -h 0.0.0.0 -p 80

app = Flask("Nice Admin")

# @app.route("/assets/<path:path>")
# def assets(path):
#     return send_from_directory("assets", path)

# @app.route("/forms/<path:path>")
# def forms(path):
#     return send_from_directory("forms", path)

@app.route("/<path:path>")
def root(path):
    if path.endswith(".html"):
        return render_template(path)
    else:
        return send_from_directory("./", path)
    
@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=81)