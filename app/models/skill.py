from app.extensions import db


class Skill(db.Model):
    __tablename__ = 'skills'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    skill_name = db.Column(db.String(100), nullable=False)
    skill_category = db.Column(db.String(100), nullable=True)  # e.g. Technical, Soft
    proficiency_level = db.Column(db.String(50), nullable=True)

    resume = db.relationship('Resume', backref=db.backref('skills', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'skill_name': self.skill_name,
            'skill_category': self.skill_category,
            'proficiency_level': self.proficiency_level,
        }
