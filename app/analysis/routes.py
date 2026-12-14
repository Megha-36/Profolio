from flask import Blueprint, jsonify, render_template, request, session

from app.auth.routes import login_required
from app.extensions import db
from app.models.ats_analysis import ATSAnalysis
from app.models.job_description import JobDescription
from app.models.resume import Resume
from app.services.ats_service import analyze_resume_against_job


analysis_bp = Blueprint('analysis', __name__, template_folder='../templates')


def _owned_resume(resume_id):
    resume = db.session.get(Resume, resume_id)
    if resume is None:
        return None, (jsonify({'error': 'Resume not found'}), 404)
    if resume.student_id != session.get('user_id'):
        return None, (jsonify({'error': 'Unauthorized'}), 403)
    return resume, None


@analysis_bp.route('/resumes/<int:resume_id>', methods=['GET'])
@login_required
def dashboard(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    latest = (
        ATSAnalysis.query
        .filter_by(resume_id=resume.id)
        .order_by(ATSAnalysis.created_at.desc())
        .first()
    )
    return render_template('analysis/dashboard.html', resume=resume, latest=latest)


@analysis_bp.route('/resumes/<int:resume_id>', methods=['POST'])
@login_required
def analyze(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error

    payload = request.get_json(silent=True) or {}
    content = (payload.get('content') or '').strip()
    if len(content) < 40:
        return jsonify({'error': 'Paste a job description of at least 40 characters'}), 400

    result = analyze_resume_against_job(resume.content_json or {}, content)
    job_description = JobDescription(
        student_id=session.get('user_id'),
        resume_id=resume.id,
        title=(payload.get('title') or '').strip()[:255] or None,
        company=(payload.get('company') or '').strip()[:255] or None,
        content=content,
        extracted_keywords=result['keywords'],
    )
    db.session.add(job_description)
    db.session.flush()

    analysis = ATSAnalysis(
        student_id=session.get('user_id'),
        resume_id=resume.id,
        job_description_id=job_description.id,
        matched_keywords=result['matched_keywords'],
        missing_keywords=result['missing_keywords'],
        required_keywords=result['required_keywords'],
        preferred_keywords=result['preferred_keywords'],
        match_percentage=result['match_percentage'],
        suggestions=result['suggestions'],
    )
    db.session.add(analysis)
    resume.ats_score = result['match_percentage']
    db.session.commit()

    return jsonify({
        'message': 'Job description analyzed',
        'analysis': analysis.to_dict(),
        'keywords': result['keywords'],
        'missing_sections': result['missing_sections'],
        'required_keywords': result['required_keywords'],
        'preferred_keywords': result['preferred_keywords'],
        'disclaimer': 'This is an indicative content comparison, not a guarantee of ATS selection.',
    }), 201


@analysis_bp.route('/resumes/<int:resume_id>/latest', methods=['GET'])
@login_required
def latest(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    analysis = (
        ATSAnalysis.query
        .filter_by(resume_id=resume.id)
        .order_by(ATSAnalysis.created_at.desc())
        .first()
    )
    if analysis is None:
        return jsonify({'analysis': None}), 200
    return jsonify({'analysis': analysis.to_dict()}), 200
