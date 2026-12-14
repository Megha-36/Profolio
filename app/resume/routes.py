import os

from flask import Blueprint, current_app, jsonify, request, session, render_template, send_from_directory, redirect, url_for
from sqlalchemy.exc import IntegrityError

from app.auth.routes import login_required
from app.extensions import db
from app.models.generated_file import GeneratedFile
from app.models.resume import Resume
from app.models.resume_template import ResumeTemplate
from app.models.resume_version import ResumeVersion
from app.models.user import User
from app.services.document_service import (
    generate_docx,
    generate_html,
    generate_pdf,
    generate_txt,
)
from app.services.resume_data_service import (
    DEFAULT_SECTION_ORDER,
    normalize_resume_data,
    persist_resume_sections,
    validate_resume_data,
)
from app.services.storage_service import storage


resume_bp = Blueprint('resume', __name__, template_folder='../templates')
RESUME_TYPES = {
    'student',
    'fresher',
    'intern',
    'experienced_professional',
    'freelancer',
    'entrepreneur',
}


def _owned_resume(resume_id):
    resume = db.session.get(Resume, resume_id)
    if resume is None:
        return None, (jsonify({'error': 'Resume not found'}), 404)
    if resume.student_id != session.get('user_id'):
        return None, (jsonify({'error': 'Unauthorized'}), 403)
    return resume, None


def _apply_payload(resume, payload):
    data = normalize_resume_data(payload.get('data') or payload)
    errors = validate_resume_data(data)
    resume_type = (payload.get('resume_type', resume.resume_type or 'student') or '').strip()
    if resume_type not in RESUME_TYPES:
        errors.append('Profile type is invalid.')
    if errors:
        return data, errors

    resume.title = (payload.get('title') or resume.title or 'Untitled Resume').strip()[:200]
    resume.summary = data['summary']
    resume.professional_headline = (
        payload.get('professional_headline')
        or data['personal'].get('professional_headline')
        or ''
    ).strip()[:255] or None
    resume.target_role = (payload.get('target_role', resume.target_role) or '').strip()[:255] or None
    resume.resume_type = resume_type[:50]
    resume.content_json = data
    resume.section_order = payload.get('section_order') or DEFAULT_SECTION_ORDER
    resume.design_json = payload.get('design') or {}
    persist_resume_sections(resume, data)
    return data, []


def _generate_initial_exports(resume, data):
    output_dir = os.path.join(os.getcwd(), 'static', 'resumes')
    os.makedirs(output_dir, exist_ok=True)
    pdf_path = os.path.join(output_dir, f"resume_{resume.id}.pdf")
    docx_path = os.path.join(output_dir, f"resume_{resume.id}.docx")

    errors = []
    try:
        generate_pdf(data, pdf_path, _template_context(resume), resume.section_order)
    except Exception:
        current_app.logger.exception('PDF generation failed for resume %s', resume.id)
        errors.append('PDF')
        pdf_path = None

    try:
        generate_docx(data, docx_path, _template_context(resume), resume.section_order)
    except Exception:
        current_app.logger.exception('DOCX generation failed for resume %s', resume.id)
        errors.append('DOCX')
        docx_path = None

    if errors:
        for path in (pdf_path, docx_path):
            if path and os.path.exists(path):
                os.remove(path)
        raise RuntimeError(f"{' and '.join(errors)} export generation failed")

    if pdf_path:
        pdf_path = storage.save(pdf_path, f"resume-{resume.id}/resume-{resume.id}-v1.pdf")
    if docx_path:
        docx_path = storage.save(docx_path, f"resume-{resume.id}/resume-{resume.id}-v1.docx")
    return pdf_path, docx_path


def _template_context(resume):
    if resume.template is None:
        config = {'accent': '#111827', 'font': 'Arial'}
        config.update(resume.design_json or {})
        return {'layout': 'ats-classic', 'config': config}
    return {
        'layout': resume.template.layout,
        'config': {
            **(resume.template.config_json or {}),
            **(resume.design_json or {}),
        },
    }


@resume_bp.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    user_id = session.get('user_id')
    user = db.session.get(User, user_id)
    resumes = Resume.query.filter_by(student_id=user_id).order_by(Resume.updated_at.desc()).all()
    return render_template('resume/dashboard.html', user=user, resumes=resumes)


@resume_bp.route('/create', methods=['GET'])
@login_required
def create():
    templates = ResumeTemplate.query.filter_by(is_active=True).order_by(ResumeTemplate.name).all()
    return render_template('resume/create.html', templates=templates)


@resume_bp.route('/<int:resume_id>/information', methods=['GET'])
@login_required
def information(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    editor_data = dict(resume.content_json or {})
    editor_data['personal'] = {
        **(editor_data.get('personal') or {}),
        'professional_headline': resume.professional_headline or '',
    }
    return render_template('resume/information.html', resume=resume, resume_data=editor_data)


@resume_bp.route('/<int:resume_id>/export', methods=['GET'])
@login_required
def export_page(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    files = (
        GeneratedFile.query
        .filter_by(resume_id=resume.id)
        .order_by(GeneratedFile.generated_at.desc())
        .all()
    )
    return render_template('resume/export.html', resume=resume, files=files)


@resume_bp.route('/templates', methods=['GET'])
def template_gallery():
    templates = ResumeTemplate.query.filter_by(is_active=True).order_by(ResumeTemplate.name).all()
    resume_id = request.args.get('resume_id', type=int)
    if resume_id is not None:
        resume, error = _owned_resume(resume_id)
        if error:
            return error
    return render_template(
        'resume/templates.html',
        templates=templates,
        resume_id=resume_id,
    )


@resume_bp.route('', methods=['GET'])

def list_resumes():
    resumes = Resume.query.filter_by(student_id=session.get('user_id')).order_by(Resume.updated_at.desc()).all()
    return jsonify({'message': 'Resumes retrieved successfully', 'resumes': [resume.to_dict() for resume in resumes]}), 200


@resume_bp.route('', methods=['POST'])
@login_required
def create_resume():
    payload = request.get_json(silent=True) or {}
    data = normalize_resume_data(payload.get('data') or payload)
    errors = validate_resume_data(data)
    if errors:
        return jsonify({'error': 'Validation failed', 'details': errors}), 400

    template_id = payload.get('template_id')
    if template_id is not None and db.session.get(ResumeTemplate, template_id) is None:
        return jsonify({'error': 'Template not found'}), 400
    resume_type = (payload.get('resume_type') or 'student').strip()
    if resume_type not in RESUME_TYPES:
        return jsonify({'error': 'Profile type is invalid'}), 400

    resume = Resume(
        title=(payload.get('title') or f"{data['personal']['name'] or 'Untitled'} Resume").strip()[:200],
        student_id=session.get('user_id'),
        template_id=template_id,
        professional_headline=(
            payload.get('professional_headline')
            or data['personal'].get('professional_headline')
            or ''
        ).strip()[:255] or None,
        target_role=(payload.get('target_role') or '').strip()[:255] or None,
        resume_type=resume_type[:50],
        status=payload.get('status') or 'draft',
        summary=data['summary'],
        content_json=data,
        section_order=payload.get('section_order') or DEFAULT_SECTION_ORDER,
        design_json=payload.get('design') or {},
    )
    db.session.add(resume)
    db.session.flush()
    persist_resume_sections(resume, data)

    pdf_path, docx_path = _generate_initial_exports(resume, data)
    if pdf_path:
        db.session.add(GeneratedFile(
            resume_id=resume.id,
            pdf_path=pdf_path,
            file_path=pdf_path,
            file_format='pdf',
            file_size=os.path.getsize(pdf_path) if not pdf_path.startswith('s3://') and os.path.exists(pdf_path) else None,
            version_number=1,
        ))
    if docx_path:
        db.session.add(GeneratedFile(
            resume_id=resume.id,
            word_path=docx_path,
            file_path=docx_path,
            file_format='docx',
            file_size=os.path.getsize(docx_path) if not docx_path.startswith('s3://') and os.path.exists(docx_path) else None,
            version_number=1,
        ))

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Resume could not be created'}), 400
    except RuntimeError as exc:
        db.session.rollback()
        return jsonify({'error': str(exc)}), 500

    return jsonify({
        'message': 'Resume created successfully',
        'resume': resume.to_dict(),
        'pdf_url': f"/resumes/download/{resume.id}/pdf" if pdf_path else None,
        'docx_url': f"/resumes/download/{resume.id}/docx" if docx_path else None,
    }), 201


@resume_bp.route('/new', methods=['GET'])
@login_required
def new_resume():
    template_id = request.args.get('template_id', type=int)
    if template_id is not None:
        template = db.session.get(ResumeTemplate, template_id)
        if template is None or not template.is_active:
            return jsonify({'error': 'Template not found'}), 400
    resume = Resume(
        title='Untitled Resume',
        student_id=session.get('user_id'),
        template_id=template_id,
        status='draft',
        resume_type='student',
        content_json={
            'personal': {
                'name': '',
                'professional_headline': '',
                'email': '',
                'phone': '',
                'location': '',
                'linkedin': '',
                'github': '',
                'website': '',
            },
            'summary': '',
            'education': [],
            'skills': [],
            'projects': [],
            'experience': [],
            'certifications': [],
            'achievements': [],
        },
        section_order=DEFAULT_SECTION_ORDER,
        design_json={'font': 'Inter', 'accent': '#147d78'},
    )
    db.session.add(resume)
    db.session.commit()
    return redirect(url_for('resume.editor', resume_id=resume.id))


@resume_bp.route('/<int:resume_id>', methods=['GET'])
@login_required
def get_resume(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    return jsonify({'resume': resume.to_dict()}), 200


@resume_bp.route('/<int:resume_id>', methods=['PUT'])
@login_required
def autosave_resume(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error

    payload = request.get_json(silent=True) or {}
    _, errors = _apply_payload(resume, payload)
    if errors:
        db.session.rollback()
        return jsonify({'error': 'Validation failed', 'details': errors}), 400

    db.session.commit()
    return jsonify({'message': 'Resume autosaved', 'resume': resume.to_dict()}), 200


@resume_bp.route('/<int:resume_id>/editor', methods=['GET'])
@login_required
def editor(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    templates = ResumeTemplate.query.filter_by(is_active=True).order_by(ResumeTemplate.name).all()
    editor_data = dict(resume.content_json or {})
    editor_data['personal'] = {
        **(editor_data.get('personal') or {}),
        'professional_headline': resume.professional_headline or '',
        'profile_image': db.session.get(User, resume.student_id).profile_image,
    }
    return render_template(
        'resume/editor.html',
        resume=resume,
        resume_data=editor_data,
        templates=templates,
        template_layout=resume.template.layout if resume.template else 'ats-classic',
        template_config=resume.template.config_json if resume.template else {},
    )


@resume_bp.route('/<int:resume_id>/duplicate', methods=['POST'])
@login_required
def duplicate_resume(resume_id):
    source, error = _owned_resume(resume_id)
    if error:
        return error

    duplicate = Resume(
        title=f"{source.title} (Copy)",
        student_id=source.student_id,
        template_id=source.template_id,
        professional_headline=source.professional_headline,
        target_role=source.target_role,
        resume_type=source.resume_type,
        status='draft',
        summary=source.summary,
        content_json=source.content_json,
        section_order=source.section_order,
        design_json=source.design_json,
    )
    db.session.add(duplicate)
    db.session.flush()
    persist_resume_sections(duplicate, normalize_resume_data(source.content_json))
    db.session.commit()
    return jsonify({'message': 'Resume duplicated', 'resume': duplicate.to_dict()}), 201


@resume_bp.route('/<int:resume_id>/template', methods=['PATCH'])
@login_required
def change_template(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    template_id = (request.get_json(silent=True) or {}).get('template_id')
    template = db.session.get(ResumeTemplate, template_id)
    if template is None or not template.is_active:
        return jsonify({'error': 'Template not found'}), 400
    resume.template_id = template.id
    db.session.commit()
    return jsonify({'message': 'Template updated', 'resume': resume.to_dict()}), 200


@resume_bp.route('/<int:resume_id>/rename', methods=['PATCH'])
@login_required
def rename_resume(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    title = (request.get_json(silent=True) or {}).get('title', '').strip()
    if not title:
        return jsonify({'error': 'A resume title is required'}), 400
    resume.title = title[:200]
    db.session.commit()
    return jsonify({'message': 'Resume renamed', 'resume': resume.to_dict()}), 200


@resume_bp.route('/<int:resume_id>/versions', methods=['GET'])
@login_required
def list_versions(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    versions = (
        ResumeVersion.query
        .filter_by(resume_id=resume.id)
        .order_by(ResumeVersion.version_number.desc())
        .all()
    )
    return jsonify({'versions': [version.to_dict() for version in versions]}), 200


@resume_bp.route('/<int:resume_id>/versions', methods=['POST'])
@login_required
def create_version(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    latest = (
        ResumeVersion.query
        .filter_by(resume_id=resume.id)
        .order_by(ResumeVersion.version_number.desc())
        .first()
    )
    version_number = (latest.version_number + 1) if latest else 1
    version = ResumeVersion(
        resume_id=resume.id,
        version_number=version_number,
        snapshot_json={
            'resume': resume.to_dict(),
            'content': resume.content_json or {},
            'section_order': resume.section_order or DEFAULT_SECTION_ORDER,
            'design': resume.design_json or {},
        },
        created_by=session.get('user_id'),
    )
    db.session.add(version)
    db.session.commit()
    return jsonify({'message': 'Version saved', 'version': version.to_dict()}), 201


@resume_bp.route('/<int:resume_id>/versions/<int:version_number>/restore', methods=['POST'])
@login_required
def restore_version(resume_id, version_number):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    version = ResumeVersion.query.filter_by(
        resume_id=resume.id,
        version_number=version_number,
    ).first()
    if version is None:
        return jsonify({'error': 'Version not found'}), 404

    snapshot = version.snapshot_json or {}
    data = normalize_resume_data(snapshot.get('content') or {})
    errors = validate_resume_data(data)
    if errors:
        return jsonify({'error': 'Saved version is invalid', 'details': errors}), 400

    resume.content_json = data
    resume.summary = data['summary']
    resume.section_order = snapshot.get('section_order') or DEFAULT_SECTION_ORDER
    resume.design_json = snapshot.get('design') or {}
    resume.professional_headline = data['personal'].get('professional_headline') or None
    persist_resume_sections(resume, data)
    db.session.commit()
    return jsonify({'message': 'Version restored', 'resume': resume.to_dict()}), 200


@resume_bp.route('/<int:resume_id>', methods=['DELETE'])
@login_required
def delete_resume(resume_id):
    resume, error = _owned_resume(resume_id)
    if error:
        return error
    db.session.delete(resume)
    db.session.commit()
    return jsonify({'message': 'Resume deleted'}), 200


@resume_bp.route('/download/<int:resume_id>/<fmt>', methods=['GET'])
@login_required
def download_resume(resume_id, fmt):
    if fmt not in {'pdf', 'docx', 'txt', 'html'}:
        return jsonify({'error': 'Invalid format'}), 400

    resume, error = _owned_resume(resume_id)
    if error:
        return error

    generated = (
        GeneratedFile.query
        .filter_by(resume_id=resume.id, file_format=fmt)
        .order_by(GeneratedFile.version_number.desc(), GeneratedFile.generated_at.desc())
        .first()
    )
    path = None
    if generated:
        path = generated.file_path
        if not path:
            path = generated.pdf_path if fmt == 'pdf' else generated.word_path
    if not path:
        legacy_path = os.path.join(os.getcwd(), 'static', 'resumes', f"resume_{resume.id}.{fmt}")
        if os.path.exists(legacy_path):
            path = legacy_path
    if path and path.startswith('s3://'):
        try:
            return redirect(storage.download_url(path))
        except Exception:
            current_app.logger.exception('S3 download URL generation failed')
            return jsonify({'error': 'Stored file could not be accessed'}), 500
    if not path or not os.path.exists(path):
        return jsonify({'error': 'File not found. Export the resume again.'}), 404

    return send_from_directory(
        os.path.dirname(os.path.abspath(path)),
        os.path.basename(path),
        as_attachment=True,
    )


@resume_bp.route('/<int:resume_id>/export/<fmt>', methods=['POST'])
@login_required
def export_resume(resume_id, fmt):
    if fmt not in {'pdf', 'docx', 'txt', 'html'}:
        return jsonify({'error': 'Invalid format'}), 400

    resume, error = _owned_resume(resume_id)
    if error:
        return error

    latest = (
        GeneratedFile.query
        .filter_by(resume_id=resume.id, file_format=fmt)
        .order_by(GeneratedFile.version_number.desc())
        .first()
    )
    version = (latest.version_number + 1) if latest else 1
    output_dir = os.path.join(os.getcwd(), 'static', 'resumes')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"resume_{resume.id}_{fmt}_v{version}.{fmt}")
    generator = {
        'pdf': generate_pdf,
        'docx': generate_docx,
        'txt': generate_txt,
        'html': generate_html,
    }[fmt]

    try:
        generator(
            resume.content_json or {},
            output_path,
            _template_context(resume),
            resume.section_order,
        )
    except Exception:
        current_app.logger.exception('Export failed for resume %s format %s', resume.id, fmt)
        if os.path.exists(output_path):
            os.remove(output_path)
        return jsonify({'error': f'{fmt.upper()} export failed'}), 500

    file_size = os.path.getsize(output_path)
    stored_path = storage.save(output_path, f"resume-{resume.id}/{os.path.basename(output_path)}")
    generated = GeneratedFile(
        resume_id=resume.id,
        file_format=fmt,
        file_path=stored_path,
        file_size=file_size,
        version_number=version,
        pdf_path=stored_path if fmt == 'pdf' else None,
        word_path=stored_path if fmt == 'docx' else None,
    )
    db.session.add(generated)
    db.session.commit()
    return jsonify({
        'message': f'{fmt.upper()} export generated',
        'download_url': f"/resumes/download/{resume.id}/{fmt}",
        'version_number': version,
        'file_size': generated.file_size,
    }), 201
