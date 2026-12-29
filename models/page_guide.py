from extensions import db


class PageGuideDismissal(db.Model):
    """Account-scoped guide preferences; no task or browsing content is stored."""
    __tablename__ = "page_guide_dismissals"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    guide_key = db.Column(db.String(40), primary_key=True)
