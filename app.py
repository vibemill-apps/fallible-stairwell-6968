import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///spatial_study.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    location = db.Column(db.String(200), default="")
    completed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    username = db.Column(db.String(80), nullable=False)  # associate with session user

with app.app_context():
    db.create_all()

@app.route("/")
def index():
    if "username" not in session:
        return redirect(url_for("login"))
    username = session["username"]
    location_filter = request.args.get("location", "")
    query = Task.query.filter_by(username=username)
    if location_filter:
        query = query.filter_by(location=location_filter)
    tasks = query.order_by(Task.created_at.desc()).all()
    # Get distinct locations for filter dropdown
    locations = [loc[0] for loc in db.session.query(Task.location).filter(Task.username == username).distinct().all() if loc[0]]
    return render_template("index.html", tasks=tasks, locations=locations, current_location=location_filter)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if username:
            session["username"] = username
            flash(f"Welcome, {username}!", "success")
            return redirect(url_for("index"))
        else:
            flash("Please enter a name.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    flash("Logged out.", "info")
    return redirect(url_for("login"))

@app.route("/tasks/create", methods=["POST"])
def create_task():
    if "username" not in session:
        return redirect(url_for("login"))
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    location = request.form.get("location", "").strip()
    if not title:
        flash("Title is required.", "danger")
        return redirect(url_for("index"))
    task = Task(
        title=title,
        description=description,
        location=location,
        username=session["username"]
    )
    db.session.add(task)
    db.session.commit()
    flash("Task created!", "success")
    return redirect(url_for("index"))

@app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    if "username" not in session:
        return redirect(url_for("login"))
    task = Task.query.get_or_404(task_id)
    if task.username != session["username"]:
        flash("Not your task.", "danger")
        return redirect(url_for("index"))
    task.completed = not task.completed
    db.session.commit()
    return redirect(url_for("index"))

@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    if "username" not in session:
        return redirect(url_for("login"))
    task = Task.query.get_or_404(task_id)
    if task.username != session["username"]:
        flash("Not your task.", "danger")
        return redirect(url_for("index"))
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "info")
    return redirect(url_for("index"))

@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    if "username" not in session:
        return redirect(url_for("login"))
    task = Task.query.get_or_404(task_id)
    if task.username != session["username"]:
        flash("Not your task.", "danger")
        return redirect(url_for("index"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        if not title:
            flash("Title is required.", "danger")
            return render_template("edit.html", task=task)
        task.title = title
        task.description = description
        task.location = location
        db.session.commit()
        flash("Task updated!", "success")
        return redirect(url_for("index"))
    return render_template("edit.html", task=task)

if __name__ == "__main__":
    app.run(debug=True)
# works
