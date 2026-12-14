from app.extensions import db


class Achievement(db.Model):
    __tablename__ = 'achievements'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    achievement_title = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(100), nullable=True)
    date = db.Column(db.String(50), nullable=True)
    organization = db.Column(db.String(255), nullable=True)

    resume = db.relationship('Resume', backref=db.backref('achievements', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'title': self.title,
            'achievement_title': self.achievement_title or self.title,
            'description': self.description,
            'category': self.category,
            'date': self.date,
            'organization': self.organization,
        }
