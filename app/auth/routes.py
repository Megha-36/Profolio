import functools
import os
import re
from io import BytesIO
from uuid import uuid4
from PIL import Image
from werkzeug.utils import secure_filename
from flask import Blueprint, jsonify, render_template, request, redirect, url_for, session, flash
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models.admin import Admin
from app.models.chat_message import ChatMessage
from app.models.generated_file import GeneratedFile
from app.models.resume import Resume
from app.models.user import User

auth_bp = Blueprint('auth', __name__, template_folder='../templates')
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if session.get('user_id') is None:
            return redirect(url_for('auth.login'))
        return view(**kwargs)
    return wrapped_view


def admin_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        user_id = session.get('user_id')
        if user_id is None:
            return redirect(url_for('auth.login'))
        admin = Admin.query.filter_by(user_id=user_id, is_active=True).first()
        if admin is None:
            return 'Unauthorized', 403
        return view(**kwargs)
    return wrapped_view

@auth_bp.route('/register', methods=('GET', 'POST'))
def register():
    if request.method == 'POST':
        username = request.form['username']
        name = request.form.get('name', '').strip()
        email = request.form['email']
        password = request.form['password']
        
        error = None
        if not username:
            error = 'Username is required.'
        elif not password:
            error = 'Password is required.'
        elif len(password) < 8:
            error = 'Password must be at least 8 characters.'
        elif not email:
            error = 'Email is required.'
        elif not EMAIL_RE.fullmatch(email):
            error = 'Enter a valid email address.'
            
        if error is None:
            try:
                user = User(username=username, name=name or username, email=email)
                user.set_password(password)
                db.session.add(user)
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                error = f"User '{username}' or email '{email}' is already registered."
            else:
                # Log the user in automatically after successful registration
                session.clear()
                session['user_id'] = user.id
                # Redirect directly to the chatbot page
                return redirect(url_for('chat.chat_page'))
                
        flash(error)
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        error = None
        if user is None:
            error = 'Incorrect username.'
        elif not user.check_password(password):
            error = 'Incorrect password.'
            
        if error is None:
            session.clear()
            session['user_id'] = user.id
            if Admin.query.filter_by(user_id=user.id, is_active=True).first():
                return redirect(url_for('admin.dashboard'))
            return redirect(url_for('chat.chat_page'))
            
        flash(error)
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile/photo', methods=['POST'])
@login_required
def upload_profile_photo():
    upload = request.files.get('photo')
    if upload is None or not upload.filename:
        return jsonify({'error': 'Choose a profile photo'}), 400

    allowed = {'image/jpeg', 'image/png', 'image/webp'}
    if upload.mimetype not in allowed:
        return jsonify({'error': 'Use a JPEG, PNG, or WebP image'}), 400

    try:
        image = Image.open(upload.stream)
        image.verify()
        upload.stream.seek(0)
        image = Image.open(upload.stream).convert('RGB')
        image.thumbnail((800, 800), Image.Resampling.LANCZOS)
    except Exception:
        return jsonify({'error': 'The uploaded image is invalid'}), 400

    upload_dir = os.path.join(os.getcwd(), 'static', 'uploads', 'profile_images')
    os.makedirs(upload_dir, exist_ok=True)
    filename = f"{uuid4().hex}.jpg"
    path = os.path.join(upload_dir, filename)
    image.save(path, format='JPEG', quality=88, optimize=True)

    user = db.session.get(User, session.get('user_id'))
    old_path = user.profile_image
    user.profile_image = f"/static/uploads/profile_images/{filename}"
    db.session.commit()

    if old_path and old_path.startswith('/static/'):
        old_disk_path = os.path.join(os.getcwd(), old_path.lstrip('/').replace('/', os.sep))
        if os.path.exists(old_disk_path):
            os.remove(old_disk_path)
    return jsonify({'message': 'Profile photo updated', 'profile_image': user.profile_image}), 200


@auth_bp.route('/profile/photo', methods=['DELETE'])
@login_required
def delete_profile_photo():
    user = db.session.get(User, session.get('user_id'))
    old_path = user.profile_image
    user.profile_image = None
    db.session.commit()
    if old_path and old_path.startswith('/static/'):
        old_disk_path = os.path.join(os.getcwd(), old_path.lstrip('/').replace('/', os.sep))
        if os.path.exists(old_disk_path):
            os.remove(old_disk_path)
    return jsonify({'message': 'Profile photo removed'}), 200


@auth_bp.route('/account/export', methods=['GET'])
@login_required
def export_account_data():
    user = db.session.get(User, session.get('user_id'))
    resumes = Resume.query.filter_by(student_id=user.id).all()
    payload = {
        'account': user.to_dict(),
        'resumes': [resume.to_dict() for resume in resumes],
        'chat_history': [
            message.to_dict()
            for message in ChatMessage.query.filter_by(student_id=user.id).all()
        ],
        'generated_files': [
            generated.to_dict()
            for generated in GeneratedFile.query.filter(GeneratedFile.resume_id.in_([resume.id for resume in resumes])).all()
        ],
    }
    response = jsonify(payload)
    response.headers['Content-Disposition'] = 'attachment; filename="cnp-export-account-data.json"'
    return response


@auth_bp.route('/account', methods=['DELETE'])
@login_required
def delete_account():
    payload = request.get_json(silent=True) or {}
    if payload.get('confirmed') is not True:
        return jsonify({'error': 'Explicit confirmation is required'}), 400
    user = db.session.get(User, session.get('user_id'))
    if Admin.query.filter_by(user_id=user.id).first():
        return jsonify({'error': 'Administrator accounts must be removed by a system administrator'}), 400
    db.session.delete(user)
    db.session.commit()
    session.clear()
    return jsonify({'message': 'Account and associated data deleted'}), 200


@auth_bp.route('/account', methods=['GET'])
@login_required
def account():
    user = db.session.get(User, session.get('user_id'))
    return render_template('auth/account.html', user=user)
