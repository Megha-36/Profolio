from app.extensions import db


class Experience(db.Model):
    __tablename__ = 'experience'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    company = db.Column(db.String(255), nullable=False)
    company_name = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(255), nullable=True)
    job_title = db.Column(db.String(255), nullable=True)
    employment_type = db.Column(db.String(50), nullable=True)
    description = db.Column(db.Text, nullable=True)
    start_date = db.Column(db.String(50), nullable=True)   # stored as string e.g. "June 2023"
    end_date = db.Column(db.String(50), nullable=True)     # nullable for current positions
    responsibilities = db.Column(db.Text, nullable=True)
    achievements = db.Column(db.Text, nullable=True)
    technologies = db.Column(db.Text, nullable=True)

    resume = db.relationship('Resume', backref=db.backref('experience', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'company': self.company,
            'company_name': self.company_name or self.company,
            'role': self.role,
            'job_title': self.job_title or self.role,
            'employment_type': self.employment_type,
            'description': self.description,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'responsibilities': self.responsibilities or self.description,
            'achievements': self.achievements,
            'technologies': self.technologies,
        }
