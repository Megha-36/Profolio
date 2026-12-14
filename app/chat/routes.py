import json
import uuid

from flask import Blueprint, jsonify, request, session, render_template

from app.auth.routes import login_required
from app.extensions import db
from app.models.chat_message import ChatMessage
from app.models.resume import Resume
from app.services.llm_service import ask, optimize_resume_content
from app.services.rag_service import retrieve_context
from app.services.resume_data_service import (
    normalize_resume_data,
    persist_resume_sections,
    validate_resume_data,
)


chat_bp = Blueprint('chat', __name__)


@chat_bp.route('', methods=['GET'])
def chat_page():
    from app.services.llm_service import MODEL
    return render_template('index.html', model=MODEL)


@chat_bp.route('/message', methods=['POST'])
def send_message():
    user_id = session.get('user_id')
    data = request.get_json(silent=True) or {}
    message_text = data.get('message', '').strip()
    history = data.get('history') or []

    if not message_text:
        return jsonify({'error': 'Message is required'}), 400

    try:
        context = retrieve_context(message_text)
    except Exception:
        context = None

    try:
        reply, req_payload, resp_data = ask(message_text, history=history, context=context)
        if user_id:
            conversation_id = data.get('conversation_id') or str(uuid.uuid4())
            db.session.add(ChatMessage(
                student_id=user_id,
                resume_id=data.get('resume_id'),
                conversation_id=conversation_id,
                role='user',
                message=message_text,
            ))
            db.session.add(ChatMessage(
                student_id=user_id,
                resume_id=data.get('resume_id'),
                conversation_id=conversation_id,
                role='assistant',
                message=reply,
            ))
            db.session.commit()
    except Exception as exc:
        db.session.rollback()
        return jsonify({'error': str(exc)}), 500

    return jsonify({
        'reply': reply,
        'request_json': req_payload,
        'response_json': resp_data,
    })


@chat_bp.route('/history', methods=['GET'])
def chat_history():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify([])

    messages = (
        ChatMessage.query
        .filter_by(student_id=user_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return jsonify([message.to_dict() for message in messages])


@chat_bp.route('/history/clear', methods=['POST'])
def clear_history():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'cleared': True})

    ChatMessage.query.filter_by(student_id=user_id).delete()
    db.session.commit()
    return jsonify({'cleared': True})


def _owned_resume(resume_id):
    resume = db.session.get(Resume, resume_id)
    if resume is None:
        return None, (jsonify({'error': 'Resume not found'}), 404)
    if resume.student_id != session.get('user_id'):
        return None, (jsonify({'error': 'Unauthorized'}), 403)
    return resume, None


@chat_bp.route('/optimize', methods=['POST'])
@login_required
def optimize():
    payload = request.get_json(silent=True) or {}
    resume_id = payload.get('resume_id')
    if not isinstance(resume_id, int):
        return jsonify({'error': 'A valid resume_id is required'}), 400

    resume, error = _owned_resume(resume_id)
    if error:
        return error

    try:
        resume_data = dict(resume.content_json or {})
        resume_data['target_role'] = resume.target_role
        suggestion = optimize_resume_content(
            resume_data,
            payload.get('task', ''),
            payload.get('section'),
        )
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except Exception as exc:
        return jsonify({'error': f'AI optimization failed: {exc}'}), 500

    db.session.add(ChatMessage(
        student_id=session.get('user_id'),
        resume_id=resume.id,
        conversation_id=str(uuid.uuid4()),
        role='assistant',
        message=json.dumps({
            'type': 'resume_optimization_suggestion',
            'task': payload.get('task', ''),
            'section': payload.get('section'),
            'suggestion': suggestion,
        }, ensure_ascii=False),
    ))
    db.session.commit()

    return jsonify({
        'suggestion': suggestion,
        'requires_approval': True,
        'saved': False,
    }), 200


@chat_bp.route('/approve', methods=['POST'])
@login_required
def approve_optimization():
    payload = request.get_json(silent=True) or {}
    resume_id = payload.get('resume_id')
    if not isinstance(resume_id, int):
        return jsonify({'error': 'A valid resume_id is required'}), 400
    if payload.get('approved') is not True:
        return jsonify({'error': 'Explicit approval is required before saving AI content'}), 400

    resume, error = _owned_resume(resume_id)
    if error:
        return error

    data = normalize_resume_data(resume.content_json or {})
    patches = payload.get('patches')
    if not isinstance(patches, list) or not patches:
        return jsonify({'error': 'At least one approved patch is required'}), 400

    allowed_fields = {
        'education': {'degree', 'department', 'semester', 'coursework', 'academic_achievements'},
        'skills': {'skill_category', 'proficiency_level'},
        'projects': {'description', 'role', 'duration', 'contributions', 'outcomes'},
        'experience': {'employment_type', 'responsibilities', 'achievements', 'technologies'},
        'certifications': {'credential_id'},
        'achievements': {'description', 'category'},
    }

    for patch in patches:
        if not isinstance(patch, dict) or not isinstance(patch.get('value'), str):
            return jsonify({'error': 'Every patch must contain a string value'}), 400
        section = patch.get('section')
        key = patch.get('key')
        value = patch['value'].strip()

        if section == 'summary' and key == 'summary':
            data['summary'] = value
            continue
        if section == 'personal' and key == 'professional_headline':
            data['personal']['professional_headline'] = value
            continue
        if section not in allowed_fields or key not in allowed_fields[section]:
            return jsonify({'error': f'Field {section}.{key} is not editable by AI approval'}), 400

        index = patch.get('index')
        if not isinstance(index, int) or index < 0 or index >= len(data[section]):
            return jsonify({'error': f'Invalid index for {section}'}), 400
        data[section][index][key] = value

    errors = validate_resume_data(data)
    if errors:
        return jsonify({'error': 'Validation failed', 'details': errors}), 400

    resume.content_json = data
    resume.summary = data['summary']
    resume.professional_headline = data['personal'].get('professional_headline') or None
    persist_resume_sections(resume, data)
    db.session.commit()
    return jsonify({'message': 'Approved AI changes saved', 'resume': resume.to_dict()}), 200


@chat_bp.route('/compile', methods=['POST'])
@login_required
def compile_resume():
    user_id = session.get('user_id')
    messages = (
        ChatMessage.query
        .filter_by(student_id=user_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    if not messages:
        return jsonify({'error': 'No chat history to compile'}), 400

    chat_history = ''.join(f"{message.role}: {message.message}\n" for message in messages)
    compile_prompt = (
        "Based on the following chat history, compile all the collected information into a complete, "
        "professional, ATS-friendly resume. Return the output STRICTLY as a raw JSON object with keys "
        "'personal_details', 'summary', 'education', 'skills', 'projects', 'experience', "
        "'certifications', 'achievements'. Do not include markdown or other text.\n\n"
        f"Chat History:\n{chat_history}"
    )

    try:
        reply, _, _ = ask(compile_prompt, history=[])
        cleaned = reply.strip()
        if cleaned.startswith('```json'):
            cleaned = cleaned[7:-3]
        elif cleaned.startswith('```'):
            cleaned = cleaned[3:-3]
        resume_data = json.loads(cleaned)
        return jsonify({'message': 'Resume compiled successfully', 'data': resume_data}), 200
    except Exception as exc:
        return jsonify({'error': f'Compilation failed: {exc}'}), 500
