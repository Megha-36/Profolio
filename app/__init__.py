from flask import Flask, render_template, request, session, abort
from flask_migrate import Migrate
from dotenv import load_dotenv
from hmac import compare_digest
from secrets import token_urlsafe
from time import monotonic
from collections import defaultdict
from app.extensions import db


def create_app(test_config=None) -> Flask:
    import os
    # Use root-level templates/ and static/ directories
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load_dotenv(os.path.join(root_dir, '.env'))
    app = Flask(__name__,
                template_folder=os.path.join(root_dir, 'templates'),
                static_folder=os.path.join(root_dir, 'static'))
    app.config.update(
        SECRET_KEY=os.environ.get('SECRET_KEY') or (
            'dev-secret-key' if os.environ.get('FLASK_ENV') != 'production' else None
        ),
        UPLOAD_FOLDER='static/uploads',
        SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///resume_app_v2.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('SESSION_COOKIE_SECURE', 'false').lower() == 'true',
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
    )
    if app.config['SECRET_KEY'] is None:
        raise RuntimeError('SECRET_KEY is required in production.')

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    Migrate(app, db, render_as_batch=True)

    rate_buckets = defaultdict(list)

    @app.context_processor
    def csrf_context():
        if '_csrf_token' not in session:
            session['_csrf_token'] = token_urlsafe(32)
        return {'csrf_token': lambda: session['_csrf_token']}

    @app.before_request
    def security_checks():
        if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'} and not app.config['TESTING']:
            supplied = request.headers.get('X-CSRF-Token') or request.form.get('_csrf_token')
            expected = session.get('_csrf_token')
            if not supplied or not expected or not compare_digest(supplied, expected):
                abort(403)

            origin = request.headers.get('Origin')
            if origin:
                expected_origin = request.host_url.rstrip('/')
                if origin.rstrip('/') != expected_origin:
                    abort(403)

        now = monotonic()
        key = (request.remote_addr or 'unknown', request.endpoint or request.path)
        bucket = rate_buckets[key]
        cutoff = now - 60
        while bucket and bucket[0] < cutoff:
            bucket.pop(0)
        limit = 10 if request.endpoint in {'auth.login', 'auth.register'} else 120
        if len(bucket) >= limit:
            abort(429)
        bucket.append(now)

    @app.after_request
    def security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        response.headers.setdefault(
            'Content-Security-Policy',
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'",
        )
        return response

    from app.auth.routes import auth_bp
    from app.resume.routes import resume_bp
    from app.chat.routes import chat_bp
    from app.admin.routes import admin_bp
    from app.files.routes import files_bp
    from app.embeddings.routes import embeddings_bp
    from app.analysis.routes import analysis_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(resume_bp, url_prefix='/resumes')
    app.register_blueprint(chat_bp, url_prefix='/chat')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(files_bp, url_prefix='/files')
    app.register_blueprint(embeddings_bp, url_prefix='/embeddings')
    app.register_blueprint(analysis_bp, url_prefix='/analysis')

    with app.app_context():
        from app.models.user import User                        # noqa: F401
        from app.models.resume import Resume                    # noqa: F401
        from app.models.chat_message import ChatMessage         # noqa: F401
        from app.models.education import Education              # noqa: F401
        from app.models.skill import Skill                      # noqa: F401
        from app.models.project import Project                  # noqa: F401
        from app.models.experience import Experience            # noqa: F401
        from app.models.certification import Certification      # noqa: F401
        from app.models.achievement import Achievement          # noqa: F401
        from app.models.generated_file import GeneratedFile     # noqa: F401
        from app.models.vector_metadata import VectorMetadata   # noqa: F401
        from app.models.resume_template import ResumeTemplate   # noqa: F401
        from app.models.job_description import JobDescription   # noqa: F401
        from app.models.ats_analysis import ATSAnalysis         # noqa: F401
        from app.models.admin import Admin                      # noqa: F401
        from app.models.resume_version import ResumeVersion     # noqa: F401
        if test_config and test_config.get('TESTING'):
            db.create_all(bind_key=None)

    @app.route('/')
    def index():
        return render_template('landing.html')

    @app.route('/about')
    def about():
        return render_template('about.html')

    @app.route('/health')
    def health():
        return {'status': 'ok'}, 200

    return app
