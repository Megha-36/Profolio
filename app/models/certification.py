from app.extensions import db


class Certification(db.Model):
    __tablename__ = 'certifications'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    certification_name = db.Column(db.String(255), nullable=True)
    issuer = db.Column(db.String(255), nullable=True)
    issuing_organization = db.Column(db.String(255), nullable=True)
    issue_date = db.Column(db.String(50), nullable=True)   # stored as string e.g. "March 2024"
    credential_id = db.Column(db.String(255), nullable=True)
    credential_url = db.Column(db.String(500), nullable=True)

    resume = db.relationship('Resume', backref=db.backref('certifications', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'name': self.name,
            'certification_name': self.certification_name or self.name,
            'issuer': self.issuer,
            'issuing_organization': self.issuing_organization or self.issuer,
            'issue_date': self.issue_date,
            'credential_id': self.credential_id,
            'credential_url': self.credential_url,
        }
