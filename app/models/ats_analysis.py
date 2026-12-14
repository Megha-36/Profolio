from app.extensions import db


class ATSAnalysis(db.Model):
    __tablename__ = 'ats_analyses'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    job_description_id = db.Column(
        db.Integer,
        db.ForeignKey('job_descriptions.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    matched_keywords = db.Column(db.JSON, nullable=False, default=list)
    missing_keywords = db.Column(db.JSON, nullable=False, default=list)
    required_keywords = db.Column(db.JSON, nullable=False, default=list)
    preferred_keywords = db.Column(db.JSON, nullable=False, default=list)
    match_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    suggestions = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    student = db.relationship('User', backref=db.backref('ats_analyses', lazy=True, cascade='all, delete-orphan'))
    resume = db.relationship('Resume', backref=db.backref('ats_analyses', lazy=True, cascade='all, delete-orphan'))
    job_description = db.relationship('JobDescription', backref=db.backref('ats_analyses', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'student_id': self.student_id,
            'resume_id': self.resume_id,
            'job_description_id': self.job_description_id,
            'matched_keywords': self.matched_keywords or [],
            'missing_keywords': self.missing_keywords or [],
            'required_keywords': self.required_keywords or [],
            'preferred_keywords': self.preferred_keywords or [],
            'match_percentage': float(self.match_percentage),
            'suggestions': self.suggestions or [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
