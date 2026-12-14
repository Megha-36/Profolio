from app.extensions import db


class JobDescription(db.Model):
    __tablename__ = 'job_descriptions'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='SET NULL'), nullable=True, index=True)
    title = db.Column(db.String(255), nullable=True)
    company = db.Column(db.String(255), nullable=True)
    content = db.Column(db.Text, nullable=False)
    extracted_keywords = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp(),
    )

    student = db.relationship('User', backref=db.backref('job_descriptions', lazy=True, cascade='all, delete-orphan'))
    resume = db.relationship('Resume', backref=db.backref('job_descriptions', lazy=True))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'student_id': self.student_id,
            'resume_id': self.resume_id,
            'title': self.title,
            'company': self.company,
            'content': self.content,
            'extracted_keywords': self.extracted_keywords or [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
