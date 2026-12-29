from flask import Blueprint, abort, g, jsonify, redirect, render_template, request, url_for, session
from sqlalchemy.exc import IntegrityError
from extensions import db
from models import PageGuideDismissal
from services.auth_service import login_required
from services.access_service import verify_csrf
from services.page_guides import GUIDES

help_bp = Blueprint("help", __name__)


@help_bp.get("/help")
@login_required
def index():
    return render_template("help.html", guides=GUIDES)


@help_bp.post("/help/guides/<guide_key>/dismiss")
@login_required
def dismiss(guide_key):
    return _dismiss_authenticated(guide_key)


def _dismiss_authenticated(guide_key):
    verify_csrf()
    if guide_key not in GUIDES:
        abort(404)
    if db.session.get(PageGuideDismissal, (g.current_user.id, guide_key)) is None:
        db.session.add(PageGuideDismissal(user_id=g.current_user.id, guide_key=guide_key))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            # Two tabs may acknowledge the same guide simultaneously.
            if db.session.get(PageGuideDismissal, (g.current_user.id, guide_key)) is None:
                raise
    if request.accept_mimetypes.best == "application/json":
        return jsonify(saved=True)
    return redirect(url_for("help.index"))
