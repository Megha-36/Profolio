from app.extensions import db


class GeneratedFile(db.Model):
    """Tracks the PDF and DOCX files generated for each resume."""
    __tablename__ = 'generated_files'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    pdf_path = db.Column(db.String(500), nullable=True)
    word_path = db.Column(db.String(500), nullable=True)
    file_format = db.Column(db.String(10), nullable=True)
    file_path = db.Column(db.String(500), nullable=True)
    file_size = db.Column(db.Integer, nullable=True)
    version_number = db.Column(db.Integer, nullable=False, default=1)
    generated_at = db.Column(db.DateTime, nullable=False,
                             server_default=db.func.current_timestamp())

    resume = db.relationship('Resume', backref=db.backref('generated_files', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'pdf_path': self.pdf_path,
            'word_path': self.word_path,
            'file_format': self.file_format,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'version_number': self.version_number,
            'generated_at': self.generated_at.isoformat() if self.generated_at else None,
        }
