from flask import Flask, render_template, request, redirect
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from flask import send_file
import io
from flask import session
app = Flask(__name__)
app.secret_key = "mental_wellness_secret"
# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")
db = client["mental_wellness"]
collection = db["daily_data"]
# Landing Page
@app.route("/")
def home():
    return render_template("landing.html")

# Login Page
@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]

    session["user"] = username   # store login

    return redirect("/dashboard")
@app.route("/login_page")
def login_page():
    return render_template("login.html")
# Dashboard
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/login_page")

    return render_template("dashboard.html")
# Submit Wellness Data
@app.route("/submit_data", methods=["POST"])
def submit_data():
    mood = int(request.form["mood"])
    stress = int(request.form["stress"])
    sleep = request.form["sleep"]

    # convert sleep to number
    if sleep == "below4":
        sleep_num = 3
    elif sleep == "above9":
        sleep_num = 10
    else:
        sleep_num = int(sleep)

    # calculate wellness score
    score = (mood * 20) + (sleep_num * 8) + (100 - stress)

    data = {
    "user": session["user"],   # ADD THIS
    "mood": mood,
    "stress": stress,
    "sleep": sleep,
    "score": score,
    "date": datetime.utcnow()
}

    collection.insert_one(data)

    return redirect("/dashboard")

# History Page
from datetime import datetime, timedelta

from datetime import datetime, timedelta

@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login_page")

    data = list(collection.find({
        "user": session["user"]
    }).sort("date", -1))

    return render_template("history.html", data=data)
# Insights 
@app.route("/insights")
def insights():

    if "user" not in session:
        return redirect("/login_page")

    data = list(collection.find({
        "user": session["user"]
    }).sort("_id", -1).limit(7))

    if len(data) == 0:
        return render_template("insights.html",
                               advice="No wellness data available",
                               avg_stress=0,
                               avg_sleep=0,
                               avg_mood=0,
                               entries=0)

    avg_stress = sum(int(d["stress"]) for d in data) / len(data)

    sleep_total = 0
    for d in data:
        if d["sleep"] == "below4":
            sleep_total += 3
        elif d["sleep"] == "above9":
            sleep_total += 10
        else:
            sleep_total += int(d["sleep"])

    avg_sleep = sleep_total / len(data)
    avg_mood = sum(int(d["mood"]) for d in data) / len(data)

    if avg_stress > 70:
        advice = "High stress detected."
    elif avg_sleep < 5:
        advice = "Poor sleep pattern."
    elif avg_mood < 2.5:
        advice = "Low mood trend."
    else:
        advice = "Wellness stable."

    return render_template("insights.html",
                           advice=advice,
                           avg_stress=round(avg_stress,1),
                           avg_sleep=round(avg_sleep,1),
                           avg_mood=round(avg_mood,1),
                           entries=len(data),
                           data=data)
# Weekly Report (FIXED)
from datetime import datetime

from datetime import datetime, timedelta

@app.route("/weekly")
def weekly():

    last_week = datetime.now() - timedelta(days=7)
    data = list(collection.find({
    "user": session["user"],
    "date": {"$gte": last_week}
}))
    if len(data) == 0:
        return render_template("weekly.html", no_data=True)

    # ---------- BASIC METRICS ----------
    avg_stress = sum(int(d["stress"]) for d in data) / len(data)
    avg_sleep = sum(float(d["sleep"]) for d in data) / len(data)
    avg_mood = sum(int(d["mood"]) for d in data) / len(data)

    wellness_score = int((100 - avg_stress) * 0.4 + avg_sleep * 10 * 0.3 + avg_mood * 20 * 0.3)

    # ---------- EMOTIONAL PATTERN ----------
    if avg_mood < 2:
        emotional_pattern = "Emotional distress trend observed"
    elif avg_mood < 3:
        emotional_pattern = "Mild emotional fluctuations"
    else:
        emotional_pattern = "Emotionally stable pattern"

    # ---------- STRESS BEHAVIOUR ----------
    if avg_stress > 70:
        stress_pattern = "Chronic stress activation pattern"
    elif avg_stress > 40:
        stress_pattern = "Moderate stress adaptation"
    else:
        stress_pattern = "Healthy stress regulation"

    # ---------- SLEEP RECOVERY ----------
    if avg_sleep < 5:
        sleep_pattern = "Severe sleep deprivation pattern"
    elif avg_sleep < 7:
        sleep_pattern = "Sub-optimal recovery sleep"
    else:
        sleep_pattern = "Restorative sleep pattern"

    # ---------- CLINICAL RISK ----------
    if wellness_score < 40:
        risk = "High Psychological Risk"
    elif wellness_score < 70:
        risk = "Moderate Psychological Risk"
    else:
        risk = "Low Psychological Risk"

    # ---------- FUNCTIONAL IMPACT ----------
    if avg_stress > 70:
        impact = "May affect concentration and decision making"
    elif avg_sleep < 5:
        impact = "Cognitive fatigue likely due to sleep loss"
    else:
        impact = "Minimal functional impairment"

    # ---------- THERAPY RECOMMENDATION ----------
    if risk == "High Psychological Risk":
        therapy = "Professional counselling and structured therapy recommended"
    elif risk == "Moderate Psychological Risk":
        therapy = "Mindfulness therapy and stress regulation routines advised"
    else:
        therapy = "Maintain healthy behavioural patterns"

    # ---------- RECOVERY OUTLOOK ----------
    if wellness_score < 40:
        outlook = "Recovery requires structured intervention"
    elif wellness_score < 70:
        outlook = "Improvement expected with behavioural changes"
    else:
        outlook = "Positive mental resilience trajectory"

    return render_template("weekly.html",
                           score=wellness_score,
                           emotional_pattern=emotional_pattern,
                           stress_pattern=stress_pattern,
                           sleep_pattern=sleep_pattern,
                           risk=risk,
                           impact=impact,
                           therapy=therapy,
                           outlook=outlook,
                           entries=len(data),
                           generated=datetime.now().strftime("%d %b %Y"))
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO
from flask import send_file

@app.route("/download_weekly_pdf")
def download_weekly_pdf():

    data = list(collection.find().sort("_id", -1).limit(7))

    if len(data) == 0:
        return "No data available"

    total_stress = sum(int(d["stress"]) for d in data)
    total_mood = sum(int(d["mood"]) for d in data)

    total_sleep = 0
    for d in data:
        if d["sleep"] == "below4":
            total_sleep += 3
        elif d["sleep"] == "above9":
            total_sleep += 10
        else:
            total_sleep += int(d["sleep"])

    avg_stress = total_stress / len(data)
    avg_mood = total_mood / len(data)
    avg_sleep = total_sleep / len(data)

    score = int((100 - avg_stress)*0.4 + avg_mood*20 + avg_sleep*5)

    if score > 75:
        level = "Good"
    elif score > 50:
        level = "Moderate"
    else:
        level = "Needs Attention"

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(100, 750, "Weekly Mental Wellness Report")

    pdf.setFont("Helvetica", 14)
    pdf.drawString(100, 700, f"Wellness Score: {score}/100")
    pdf.drawString(100, 670, f"Wellness Level: {level}")
    pdf.drawString(100, 640, f"Average Stress: {round(avg_stress,1)}")
    pdf.drawString(100, 610, f"Average Mood: {round(avg_mood,1)}")
    pdf.drawString(100, 580, f"Average Sleep: {round(avg_sleep,1)} hrs")

    pdf.drawString(100, 540, "Recommendation:")
    pdf.drawString(120, 510, "Maintain healthy routine and emotional balance.")

    pdf.save()
    buffer.seek(0)

    return send_file(buffer,
                     as_attachment=True,
                     download_name="Weekly_Wellness_Report.pdf",
                     mimetype='application/pdf')
# Logout (simple)
@app.route("/logout")
def logout():
    user = session.get("user")

    if user:
        collection.delete_many({"user": user})

    session.pop("user", None)
    return redirect("/login_page")
if __name__ == "__main__":
    app.run(debug=True)