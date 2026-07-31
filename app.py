from flask import Flask, render_template, request, session
from dotenv import load_dotenv
from openai import OpenAI
import os
import json
import markdown

load_dotenv()

app = Flask(__name__)
app.secret_key = "mindtrace_secret"

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


# ==========================
# HOME
# ==========================

@app.route("/")
def home():
    return render_template("index.html", answer=None)


# ==========================
# ASSESSMENT PAGE
# ==========================

@app.route("/assessment")
def assessment():
    with open("questions.json", "r") as f:
        questions = json.load(f)

    return render_template("assessment.html", questions=questions)


# ==========================
# SUBMIT ASSESSMENT
# ==========================

@app.route("/submit", methods=["POST"])
def submit():

    # Save student name
    student_name = request.form.get("student_name")
    session["student_name"] = student_name

    with open("questions.json", "r") as f:
        questions = json.load(f)

    diagnosis = []

    for q in questions:

        ans = request.form.get(f"q{q['id']}")

        diagnosis.append({
            "name": q["topic"],
            "status": "good" if ans == q["answer"] else "weak",
            "icon": "🟢" if ans == q["answer"] else "🔴"
        })

    weak = [d["name"] for d in diagnosis if d["status"] == "weak"]

    if weak:
        focus = weak[0]
        reason = f"You struggled with {focus} during the assessment."
    else:
        focus = "Excellent Work!"
        reason = "You answered all questions correctly."

    return render_template(
        "results.html",
        diagnosis=diagnosis,
        focus=focus,
        reason=reason,
        review="Tomorrow (Recommended)",
        student_name=session.get("student_name")
    )


# ==========================
# AI LESSON GENERATOR
# ==========================

def generate_lesson(prompt):

    response = client.chat.completions.create(
        model="openai/gpt-4.1-nano",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        max_tokens=900,
    )

    if not response.choices:
        raise RuntimeError("No response from AI.")

    return response.choices[0].message.content


# ==========================
# LESSON PAGE
# ==========================

@app.route("/lesson", methods=["POST"])
def lesson():

    topic = request.form["topic"]

    prompt = f"""
You are MindTrace AI.

Teach only this topic:

{topic}

Use these sections:

🎯 Learning Objective

📖 Learn

🧠 Memory Tip

✍️ Mini Practice (3 questions)

🚀 Challenge Yourself

📈 What's Next?

Keep the explanation concise.
"""

    try:

        html = markdown.markdown(
            generate_lesson(prompt)
        )

        return render_template(
            "lesson.html",
            lesson=html,
            topic=topic,
            student_name=session.get("student_name")
        )

    except Exception as e:

        return f"<h2>Lesson Generation Failed</h2><pre>{e}</pre>"


# ==========================
# OLD LEARNING PAGE
# ==========================

@app.route("/learn", methods=["POST"])
def learn():

    topic = request.form["topic"]
    level = request.form["level"]
    goal = request.form["goal"]
    study_time = request.form["study_time"]
    learning_style = request.form["learning_style"]

    prompt = f"""
You are MindTrace AI.

Topic: {topic}

Level: {level}

Goal: {goal}

Study Time: {study_time}

Learning Style: {learning_style}

Generate one personalized learning session.
"""

    try:

        answer = generate_lesson(prompt)

        return render_template(
            "index.html",
            answer=answer,
            topic=topic,
            level=level,
            goal=goal,
            study_time=study_time,
            learning_style=learning_style,
        )

    except Exception as e:

        return render_template(
            "index.html",
            answer=f"Error: {e}",
            topic=topic,
            level=level,
            goal=goal,
            study_time=study_time,
            learning_style=learning_style,
        )


# ==========================
# LOADING PAGE
# ==========================

@app.route("/loading")
def loading():

    topic = request.args.get("topic")

    return render_template(
        "loading.html",
        topic=topic
    )


# ==========================
# QUIZ PAGE
# ==========================

@app.route("/quiz")
def quiz():

    return render_template(
        "quiz.html",
        student_name=session.get("student_name")
    )


# ==========================
# RUN APP
# ==========================

if __name__ == "__main__":
    app.run(debug=True)