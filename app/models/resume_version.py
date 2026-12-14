from app.extensions import db


class ResumeVersion(db.Model):
    __tablename__ = 'resume_versions'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    version_number = db.Column(db.Integer, nullable=False)
    snapshot_json = db.Column(db.JSON, nullable=False, default=dict)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    __table_args__ = (
        db.UniqueConstraint('resume_id', 'version_number', name='uq_resume_version'),
    )

    resume = db.relationship('Resume', backref=db.backref('versions', lazy=True, cascade='all, delete-orphan'))
    creator = db.relationship('User')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'version_number': self.version_number,
            'snapshot': self.snapshot_json or {},
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
