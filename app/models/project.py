from app.extensions import db


class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    project_name = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)
    role = db.Column(db.String(255), nullable=True)
    duration = db.Column(db.String(100), nullable=True)
    technologies = db.Column(db.String(255), nullable=True)
    contributions = db.Column(db.Text, nullable=True)
    outcomes = db.Column(db.Text, nullable=True)
    github = db.Column(db.String(255), nullable=True)
    live_demo = db.Column(db.String(255), nullable=True)
    github_url = db.Column(db.String(500), nullable=True)
    live_url = db.Column(db.String(500), nullable=True)

    resume = db.relationship('Resume', backref=db.backref('projects', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'title': self.title,
            'project_name': self.project_name or self.title,
            'description': self.description,
            'role': self.role,
            'duration': self.duration,
            'technologies': self.technologies,
            'contributions': self.contributions,
            'outcomes': self.outcomes,
            'github': self.github_url or self.github,
            'live_demo': self.live_url or self.live_demo,
            'github_url': self.github_url or self.github,
            'live_url': self.live_url or self.live_demo,
        }
