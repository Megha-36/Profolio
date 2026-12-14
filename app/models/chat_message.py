from app.extensions import db


class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='SET NULL'), nullable=True, index=True)
    conversation_id = db.Column(db.String(36), nullable=False, default='legacy', index=True)
    role = db.Column(db.String(20), nullable=False, default='user')
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    timestamp = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    student = db.relationship('User', backref=db.backref('chat_messages', lazy=True, cascade='all, delete-orphan'))
    resume = db.relationship('Resume', backref=db.backref('chat_messages', lazy=True))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'student_id': self.student_id,
            'resume_id': self.resume_id,
            'conversation_id': self.conversation_id,
            'role': self.role,
            'message': self.message,
            'timestamp': (self.timestamp or self.created_at).isoformat() if (self.timestamp or self.created_at) else None,
        }
