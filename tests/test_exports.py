from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfReader

from app import create_app
from app.extensions import db
from app.models.generated_file import GeneratedFile
from app.models.resume import Resume
from app.models.resume_template import ResumeTemplate
from app.models.user import User


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def _create_resume(app):
    with app.app_context():
        user = User(username='exporter', name='Exporter', email='exporter@example.com')
        user.set_password('password')
        db.session.add(user)
        db.session.flush()
        resume = Resume(
            title='Export Resume',
            student_id=user.id,
            summary='A concise summary.',
            content_json={
                'personal': {
                    'name': 'Exporter',
                    'professional_headline': 'Software Engineer',
                    'email': 'exporter@example.com',
                    'phone': '+1 555 0100',
                    'location': 'Remote',
                    'linkedin': 'https://linkedin.com/in/exporter',
                    'github': 'https://github.com/exporter',
                    'website': 'https://example.com',
                },
                'summary': 'A concise summary.',
                'education': [],
                'skills': [{'skill_name': 'Python', 'skill_category': 'Technical', 'proficiency_level': 'Advanced'}],
                'projects': [
                    {
                        'project_name': f'Project {index}',
                        'description': 'Built and validated a useful application.',
                        'role': 'Developer',
                        'duration': '3 months',
                        'technologies': 'Python',
                        'contributions': 'Implemented core behavior.',
                        'outcomes': 'Delivered the project.',
                        'github_url': 'https://github.com/exporter/project',
                        'live_url': 'https://example.com/project',
                    }
                    for index in range(24)
                ],
                'experience': [],
                'certifications': [],
                'achievements': [],
            },
            section_order=['personal', 'summary', 'skills', 'projects'],
            design_json={},
        )
        db.session.add(resume)
        db.session.commit()
        return user.id, resume.id


def _login(client, user_id):
    with client.session_transaction() as session:
        session['user_id'] = user_id


def test_all_export_formats_are_generated_and_downloadable(app, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    user_id, resume_id = _create_resume(app)
    client = app.test_client()
    _login(client, user_id)

    paths = {}
    for file_format in ('pdf', 'docx', 'txt', 'html'):
        response = client.post(f'/resumes/{resume_id}/export/{file_format}')
        assert response.status_code == 201
        payload = response.get_json()
        assert payload['file_size'] > 0
        download = client.get(payload['download_url'])
        assert download.status_code == 200
        assert download.data

        with app.app_context():
            record = (
                GeneratedFile.query
                .filter_by(resume_id=resume_id, file_format=file_format)
                .order_by(GeneratedFile.version_number.desc())
                .first()
            )
            paths[file_format] = Path(record.file_path)

    assert len(PdfReader(paths['pdf']).pages) > 1
    assert Document(paths['docx']).paragraphs
    txt_content = paths['txt'].read_text(encoding='utf-8')
    html_content = paths['html'].read_text(encoding='utf-8')
    pdf_content = '\n'.join(page.extract_text() or '' for page in PdfReader(paths['pdf']).pages)
    docx_content = '\n'.join(paragraph.text for paragraph in Document(paths['docx']).paragraphs)
    assert 'Exporter' in txt_content
    assert '<!DOCTYPE html>' in html_content

    for label, content, markers in (
        ('TXT', txt_content, ('PROFESSIONAL SUMMARY', 'SKILLS', 'PROJECTS')),
        ('HTML', html_content, ('<section data-section="summary"', '<section data-section="skills"', '<section data-section="projects"')),
        ('PDF', pdf_content, ('PROFESSIONAL SUMMARY', 'SKILLS', 'PROJECTS')),
        ('DOCX', docx_content, ('Professional Summary', 'Technical Skills', 'Projects')),
    ):
        assert all(marker in content for marker in markers), label
        positions = [content.index(marker) for marker in markers]
        assert positions == sorted(positions)


def test_every_template_generates_pdf_docx_and_html(app, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    user_id, resume_id = _create_resume(app)
    client = app.test_client()
    _login(client, user_id)

    with app.app_context():
        if ResumeTemplate.query.count() == 0:
            layouts = [
                ('executive-pro', 'Executive Pro', 'executive'),
                ('minimalist', 'Minimalist', 'minimalist'),
                ('modern-tech', 'Modern Tech', 'modern-tech'),
                ('ats-classic', 'ATS Classic', 'ats-classic'),
                ('harvard-professional', 'Harvard Professional', 'harvard'),
                ('creative-edge', 'Creative Edge', 'creative'),
                ('nextgen-developer', 'NextGen Developer', 'developer'),
                ('career-starter', 'Career Starter', 'starter'),
                ('elite-professional', 'Elite Professional', 'elite'),
                ('global-standard', 'Global Standard', 'global'),
            ]
            db.session.add_all([
                ResumeTemplate(
                    slug=slug,
                    name=name,
                    layout=layout,
                    config_json={'accent': '#147d78', 'font': 'Arial'},
                )
                for slug, name, layout in layouts
            ])
            db.session.commit()
        templates = [
            (template.id, template.layout)
            for template in ResumeTemplate.query.order_by(ResumeTemplate.id).all()
        ]

    two_column_layouts = {'executive', 'modern-tech', 'creative', 'developer', 'elite', 'global'}
    for template_id, layout in templates:
        response = client.patch(
            f'/resumes/{resume_id}/template',
            json={'template_id': template_id},
        )
        assert response.status_code == 200
        for file_format in ('pdf', 'docx', 'html'):
            response = client.post(f'/resumes/{resume_id}/export/{file_format}')
            assert response.status_code == 201
            download = client.get(response.get_json()['download_url'])
            assert download.status_code == 200
            assert download.data
            if file_format == 'pdf':
                reader = PdfReader(BytesIO(download.data))
                assert reader.pages
                assert abs(float(reader.pages[0].mediabox.width) - 595.28) < 1
                links = [
                    annotation.get_object().get('/A', {}).get('/URI')
                    for page in reader.pages
                    for annotation in page.get('/Annots', [])
                ]
                assert 'https://github.com/exporter/project' in links
                if layout in two_column_layouts:
                    project_x_positions = set()

                    def collect_project_position(text, cm, tm, font_dict, font_size):
                        if 'Project ' in text or text.strip() == 'SKILLS':
                            project_x_positions.add(round(tm[4], 1))

                    for page in reader.pages:
                        page.extract_text(visitor_text=collect_project_position)
                    assert len(project_x_positions) >= 2
            elif file_format == 'docx':
                document = Document(BytesIO(download.data))
                assert bool(document.tables) == (layout in two_column_layouts)


def test_export_uses_customized_template_style(app, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    user_id, resume_id = _create_resume(app)
    with app.app_context():
        template = ResumeTemplate(
            slug='custom-style',
            name='Custom Style',
            description='Customized layout',
            layout='executive',
            config_json={'accent': '#123b5d', 'font': 'Arial'},
        )
        db.session.add(template)
        db.session.flush()
        resume = db.session.get(Resume, resume_id)
        resume.template_id = template.id
        resume.design_json = {'accent': '#d946ef', 'font': 'Georgia'}
        db.session.commit()

    client = app.test_client()
    _login(client, user_id)
    response = client.post(f'/resumes/{resume_id}/export/html')
    assert response.status_code == 201

    with app.app_context():
        generated = (
            GeneratedFile.query
            .filter_by(resume_id=resume_id, file_format='html')
            .order_by(GeneratedFile.version_number.desc())
            .first()
        )
        content = Path(generated.file_path).read_text(encoding='utf-8')
    assert 'class="layout-executive"' in content
    assert 'font-family: Georgia' in content
    assert '#d946ef' in content
