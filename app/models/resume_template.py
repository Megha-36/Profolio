from app.extensions import db


class ResumeTemplate(db.Model):
    __tablename__ = 'resume_templates'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(100), nullable=False, unique=True, index=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    layout = db.Column(db.String(50), nullable=False)
    thumbnail_path = db.Column(db.String(500), nullable=True)
    config_json = db.Column(db.JSON, nullable=False, default=dict)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp(),
    )

    resumes = db.relationship('Resume', back_populates='template')

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'slug': self.slug,
            'name': self.name,
            'description': self.description,
            'layout': self.layout,
            'thumbnail_path': self.thumbnail_path,
            'config': self.config_json or {},
            'is_active': self.is_active,
        }
