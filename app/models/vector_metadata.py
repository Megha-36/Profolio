from app.extensions import db


class VectorMetadata(db.Model):
    """Tracks metadata for all embeddings stored in the vector database (Pinecone)."""
    __tablename__ = 'vector_metadata'

    id = db.Column(db.Integer, primary_key=True)
    document_type = db.Column(db.String(50), nullable=False)
    document_reference = db.Column(db.Integer, nullable=True)
    reference_type = db.Column(db.String(50), nullable=False, default='document')
    reference_id = db.Column(db.Integer, nullable=True, index=True)
    embedding_id = db.Column(db.String(255), nullable=False, unique=True)  # Pinecone vector ID
    embedding_model = db.Column(db.String(255), nullable=False, default='openai/text-embedding-3-small')
    index_name = db.Column(db.String(100), nullable=True)           # Pinecone index name
    vector_database = db.Column(db.String(50), nullable=False, default='pinecone')
    created_at = db.Column(db.DateTime, nullable=False,
                           server_default=db.func.current_timestamp())

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'document_type': self.document_type,
            'document_reference': self.document_reference,
            'reference_type': self.reference_type,
            'reference_id': self.reference_id,
            'embedding_id': self.embedding_id,
            'embedding_model': self.embedding_model,
            'index_name': self.index_name,
            'vector_database': self.vector_database,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
