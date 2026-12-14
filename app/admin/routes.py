import os

from flask import Blueprint, jsonify, render_template, session

from app.auth.routes import admin_required
from app.extensions import db
from app.models.ats_analysis import ATSAnalysis
from app.models.chat_message import ChatMessage
from app.models.generated_file import GeneratedFile
from app.models.job_description import JobDescription
from app.models.resume import Resume
from app.models.user import User
from app.models.vector_metadata import VectorMetadata
from app.services.rag_service import status as rag_status
import app.services.rag_service as rag


admin_bp = Blueprint('admin', __name__, template_folder='../templates')


@admin_bp.route('/dashboard', methods=['GET'])
@admin_required
def dashboard():
    admin_user = db.session.get(User, session.get('user_id'))
    users = User.query.order_by(User.created_at.desc()).all()
    resumes = Resume.query.order_by(Resume.updated_at.desc()).all()
    files = GeneratedFile.query.order_by(GeneratedFile.generated_at.desc()).all()
    chats = ChatMessage.query.order_by(ChatMessage.created_at.desc()).limit(100).all()
    vectors = VectorMetadata.query.order_by(VectorMetadata.created_at.desc()).all()
    analyses = ATSAnalysis.query.order_by(ATSAnalysis.created_at.desc()).limit(100).all()

    vector_status = rag_status()
    vector_rows = []
    if vector_status.get('indexed'):
        try:
            index = rag._get_index()
            ids = [vector.embedding_id for vector in vectors[:50]]
            if ids:
                batch = index.fetch(ids=ids)
                for vector in vectors[:50]:
                    record = batch.get('vectors', {}).get(vector.embedding_id)
                    if not record:
                        continue
                    metadata = record.get('metadata') or {}
                    text = metadata.get('text', '')
                    vector_rows.append({
                        'id': vector.embedding_id,
                        'source': metadata.get('source', vector.reference_type),
                        'preview': ' '.join(text.split()[:15]),
                        'length': len(text),
                    })
        except Exception:
            vector_status['error'] = 'Vector details could not be fetched.'

    return render_template(
        'admin/dashboard.html',
        admin=admin_user,
        users=users,
        resumes=resumes,
        files=files,
        chats=chats,
        vectors=vectors,
        vector_rows=vector_rows,
        analyses=analyses,
        vector_status=vector_status,
    )


@admin_bp.route('/records/<entity>/<int:record_id>', methods=['DELETE'])
@admin_required
def delete_record(entity, record_id):
    model_map = {
        'users': User,
        'resumes': Resume,
        'generated_files': GeneratedFile,
        'chat_messages': ChatMessage,
        'vector_metadata': VectorMetadata,
        'job_descriptions': JobDescription,
        'ats_analyses': ATSAnalysis,
    }
    model = model_map.get(entity)
    if model is None:
        return jsonify({'error': 'Unsupported record type'}), 400

    record = db.session.get(model, record_id)
    if record is None:
        return jsonify({'error': 'Record not found'}), 404
    if entity == 'users' and record.id == session.get('user_id'):
        return jsonify({'error': 'You cannot delete your own account'}), 400

    if entity == 'vector_metadata':
        try:
            rag._get_index().delete(ids=[record.embedding_id])
        except Exception as exc:
            return jsonify({'error': f'Vector deletion failed: {exc}'}), 500

    if entity == 'generated_files':
        path = record.file_path or record.pdf_path or record.word_path
        if path and os.path.exists(path):
            os.remove(path)

    db.session.delete(record)
    db.session.commit()
    return jsonify({'message': 'Record deleted'}), 200


@admin_bp.route('/vectors/delete/<vector_id>', methods=['POST'])
@admin_required
def delete_vector(vector_id):
    try:
        rag._get_index().delete(ids=[vector_id])
        VectorMetadata.query.filter_by(embedding_id=vector_id).delete()
        db.session.commit()
        return jsonify({'success': True})
    except Exception as exc:
        db.session.rollback()
        return jsonify({'error': str(exc)}), 500
