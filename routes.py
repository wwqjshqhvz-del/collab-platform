from flask import Blueprint, jsonify, request, current_app, render_template
from sqlalchemy import text
from datetime import datetime
import secrets
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, Registered
from models import Project, ProjectMember, Milestone, Notification
from models import Post  # NEW

api = Blueprint("api", __name__)

# --- Pages ---
@api.get("/register")
def register_page():
    return render_template("register.html")

@api.get("/signin")
def signin_page():
    return render_template("signin.html")

@api.get("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")

# --- APIs ---
@api.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    name = (data.get("name") or "").strip()
    lastname = (data.get("lastname") or "").strip() or None
    password = data.get("password")

    if not email or not name or not password:
        return jsonify({"error": "Missing required fields: email, name, password"}), 400

    existing = Registered.query.filter_by(email=email).first()
    if existing:
        return jsonify({"message": "User already registered", "user": existing.to_dict()}), 200

    token64 = secrets.token_hex(32)  # 64 hex chars

    user = Registered(
        email=email,
        name=name,
        last_name=lastname,
        password_hash=generate_password_hash(password),
        token=token64,
        email_verified=False,
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({
        "message": "Registered successfully.",
        "user": user.to_dict(),
        "register_token": user.token,  # kept since you asked token creation; no email sending
    }), 201

@api.route("/signin", methods=["POST"])
def signin():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Missing required fields: email, password"}), 400

    user = Registered.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid credentials"}), 401

    # token-based login (64 hex chars)
    user.auth_token = secrets.token_hex(32)
    db.session.commit()

    return jsonify({
        "message": "Signed in successfully.",
        "token": user.auth_token,
        "user": user.to_dict(),
    }), 200

@api.get("/me")
def me():
    auth = request.headers.get("Authorization") or ""
    token = auth.removeprefix("Bearer ").strip() if auth.startswith("Bearer ") else ""

    if not token:
        return jsonify({"error": "Missing auth token"}), 401

    user = Registered.query.filter_by(auth_token=token).first()
    if not user:
        return jsonify({"error": "Invalid or expired token"}), 401

    return jsonify({"user": user.to_dict()}), 200

def _current_user_from_bearer():
    auth = request.headers.get("Authorization") or ""
    token = auth.removeprefix("Bearer ").strip() if auth.startswith("Bearer ") else ""
    if not token:
        return None
    return Registered.query.filter_by(auth_token=token).first()

@api.get("/dashboard/summary")
def dashboard_summary():
    user = _current_user_from_bearer()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    project_ids = [pm.project_id for pm in ProjectMember.query.filter_by(user_id=user.id).all()]

    projects_count = ProjectMember.query.filter_by(user_id=user.id).count()
    milestones_open = (Milestone.query
        .filter(Milestone.project_id.in_(project_ids) if project_ids else text("1=0"))
        .filter(Milestone.status != "done")
        .count()
    )
    unread_notifications = Notification.query.filter_by(user_id=user.id, read_at=None).count()

    recent_projects = (Project.query
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == user.id)
        .order_by(Project.created_at.desc())
        .limit(5)
        .all()
    )

    recent_milestones = (Milestone.query
        .filter(Milestone.project_id.in_(project_ids) if project_ids else text("1=0"))
        .order_by(Milestone.updated_at.desc())
        .limit(5)
        .all()
    )

    return jsonify({
        "counts": {
            "projects": projects_count,
            "openMilestones": milestones_open,
            "unreadNotifications": unread_notifications,
        },
        "recent": {
            "projects": [p.to_dict() for p in recent_projects],
            "milestones": [m.to_dict() for m in recent_milestones],
        }
    }), 200

@api.get("/projects")
def list_projects():
    user = _current_user_from_bearer()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    projects = (Project.query
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == user.id)
        .order_by(Project.created_at.desc())
        .all()
    )
    return jsonify({"projects": [p.to_dict() for p in projects]}), 200

@api.post("/projects")
def create_project():
    user = _current_user_from_bearer()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip() or None
    visibility = (data.get("visibility") or "private").strip()

    tags = data.get("tags")
    if isinstance(tags, list):
        tags = ",".join([str(t).strip() for t in tags if str(t).strip()])
    tags = (tags or "").strip() or None

    institutions = data.get("institutions")
    if isinstance(institutions, list):
        institutions = ",".join([str(i).strip() for i in institutions if str(i).strip()])
    institutions = (institutions or "").strip() or None

    if not title:
        return jsonify({"error": "Missing required field: title"}), 400
    if visibility not in {"private", "public", "institution"}:
        return jsonify({"error": "Invalid visibility"}), 400

    p = Project(
        title=title,
        description=description,
        tags=tags,
        visibility=visibility,
        institutions=institutions,
        created_by=user.id,
    )
    db.session.add(p)
    db.session.flush()  # get p.id

    db.session.add(ProjectMember(project_id=p.id, user_id=user.id, role="owner"))
    db.session.commit()

    return jsonify({"project": p.to_dict()}), 201

@api.get("/feed")
def feed():
    user = _current_user_from_bearer()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    items = (Post.query
        .order_by(Post.created_at.desc())
        .limit(30)
        .all()
    )
    return jsonify({"items": [p.to_dict() for p in items]}), 200

@api.post("/posts")
def create_post():
    user = _current_user_from_bearer()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    body = (data.get("body") or "").strip() or None
    topic = (data.get("topic") or "general").strip() or "general"

    if not title:
        return jsonify({"error": "Missing required field: title"}), 400
    if len(title) > 240:
        return jsonify({"error": "Title too long (max 240)"}), 400
    if len(topic) > 64:
        return jsonify({"error": "Topic too long (max 64)"}), 400

    p = Post(author_id=user.id, title=title, body=body, topic=topic)
    db.session.add(p)
    db.session.commit()

    return jsonify({"post": p.to_dict()}), 201
