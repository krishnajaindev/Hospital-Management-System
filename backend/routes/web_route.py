from flask import Blueprint, current_app, render_template


web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    return render_template("index.html", vite_url=current_app.config["FRONTEND_DEV_URL"])

