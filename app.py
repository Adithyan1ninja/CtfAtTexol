from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_from_directory,
    session,
    redirect,
    url_for,
)

app = Flask(__name__)
app.secret_key = "change-me-in-production"

TEAMS = {
    "team1": "team123",
    "team2": "foe123",
    "team3": "sad123",
    "team4": "fly123",
}

FLAGS = [
    {
        "code": "draculactf1",
        "title": "Stage 1",
        "prompt": "Enter the first challenge flag.",
        "hint1": (
            "“This is my son by name, and I am the father — a figure known from the pages "
            "of European history and gothic novels. I’ve left you a picture of him. Now "
            "tell me, who am I?”"
        ),
    },
    {
        "code": "eminem",
        "title": "Stage 2",
        "prompt": "Enter the second challenge flag.",
    },
    {
        "code": "finished123",
        "title": "Final Stage",
        "prompt": "Enter the final challenge flag assembled from your earlier answers.",
    },
]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/assets/<path:filename>")
def assets(filename: str):
    return send_from_directory(app.root_path, filename)


@app.route("/images/<path:filename>")
def images(filename: str):
    return send_from_directory(app.root_path, filename)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/login", methods=["POST", "OPTIONS"])
def login():
    if request.method == "OPTIONS":
        return "", 204

    data = request.get_json(silent=True) or {}
    team_name = (data.get("team") or "").strip().lower()
    password = data.get("password") or ""

    team_password = TEAMS.get(team_name)
    if team_password and team_password == password:
        message = f"Welcome {team_name.upper()}! Credentials verified."
        session["team"] = team_name
        session["flag_stage"] = 0
        return jsonify(
            {
                "success": True,
                "team": team_name,
                "message": message,
                "redirect": url_for("flag"),
            }
        )

    return jsonify({"success": False, "message": "Invalid team name or password."}), 401


@app.get("/flag")
def flag():
    team_name = session.get("team")
    if not team_name:
        return redirect(url_for("index"))

    current_stage = session.get("flag_stage", 0)
    total_stages = len(FLAGS)

    if current_stage >= total_stages:
        return render_template("success.html", team=team_name.upper(), total=total_stages)

    return redirect(url_for("flag_stage", stage=current_stage + 1))


@app.get("/success")
def success():
    team_name = session.get("team")
    current_stage = session.get("flag_stage", 0)
    total_stages = len(FLAGS)

    if not team_name:
        return redirect(url_for("index"))

    if current_stage < total_stages:
        return redirect(url_for("flag"))

    return render_template("success.html", team=team_name.upper(), total=total_stages)


@app.get("/flag/<int:stage>")
def flag_stage(stage: int):
    team_name = session.get("team")
    if not team_name:
        return redirect(url_for("index"))

    current_stage = session.get("flag_stage", 0)
    total_stages = len(FLAGS)

    if stage < 1 or stage > total_stages:
        return redirect(url_for("flag"))

    if stage != current_stage + 1:
        return redirect(url_for("flag"))

    flag_info = FLAGS[stage - 1]

    return render_template(
        "flag_stage.html",
        team=team_name.upper(),
        stage=stage,
        total=total_stages,
        title=flag_info["title"],
        prompt=flag_info["prompt"],
        hint1=flag_info.get("hint1"),
        hint2_link=url_for("assets", filename="base64Enc.txt"),
    )


@app.post("/submit-flag")
def submit_flag():
    team_name = session.get("team")
    if not team_name:
        return jsonify({"success": False, "message": "Session expired. Please log in."}), 401

    data = request.get_json(silent=True) or {}
    submitted_flag = (data.get("flag") or "").strip()
    stage = data.get("stage")

    try:
        stage = int(stage)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Invalid stage."}), 400

    if not submitted_flag:
        return jsonify({"success": False, "message": "Flag cannot be empty."}), 400

    current_stage = session.get("flag_stage", 0)

    if stage != current_stage + 1:
        return jsonify({"success": False, "message": "Stage mismatch."}), 400

    flag_info = FLAGS[current_stage]

    if submitted_flag == flag_info["code"]:
        session["flag_stage"] = current_stage + 1
        if session["flag_stage"] >= len(FLAGS):
            return jsonify(
                {
                    "success": True,
                    "message": "Flag correct! All stages completed.",
                    "redirect": url_for("success"),
                }
            )

        return jsonify(
            {
                "success": True,
                "message": "Flag correct! Proceed to the next stage.",
                "redirect": url_for("flag_stage", stage=stage + 1),
            }
        )

    return jsonify({"success": False, "message": "Incorrect flag."}), 400


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
