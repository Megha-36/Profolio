from app.extensions import db
from app.services.resume_data_service import resume_completeness


class Resume(db.Model):
    __tablename__ = 'resumes'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.Text, nullable=True)
    professional_headline = db.Column(db.String(255), nullable=True)
    target_role = db.Column(db.String(255), nullable=True)
    resume_type = db.Column(db.String(50), nullable=False, default='student')
    ats_score = db.Column(db.Numeric(5, 2), nullable=True)
    status = db.Column(db.String(50), nullable=False, default='draft')
    content_json = db.Column(db.JSON, nullable=False, default=dict)
    section_order = db.Column(db.JSON, nullable=False, default=list)
    design_json = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    template_id = db.Column(db.Integer, db.ForeignKey('resume_templates.id', ondelete='SET NULL'), nullable=True, index=True)

    student = db.relationship('User', backref=db.backref('resumes', lazy=True, cascade='all, delete-orphan'))
    template = db.relationship('ResumeTemplate', back_populates='resumes')

    def to_dict(self) -> dict:
        completeness = resume_completeness(self.content_json or {})
        return {
            'id': self.id,
            'title': self.title,
            'summary': self.summary,
            'professional_headline': self.professional_headline,
            'target_role': self.target_role,
            'resume_type': self.resume_type,
            'ats_score': float(self.ats_score) if self.ats_score is not None else None,
            'status': self.status,
            'template_id': self.template_id,
            'content': self.content_json or {},
            'section_order': self.section_order or [],
            'design': self.design_json or {},
            'student_id': self.student_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'completion_percentage': completeness['percentage'],
            'missing_recommended_sections': completeness['missing_recommended_sections'],
        }
