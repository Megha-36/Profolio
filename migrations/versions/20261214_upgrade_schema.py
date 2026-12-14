"""Add CNP EXPORT resume-builder schema.

Revision ID: 20261214_upgrade_schema
Revises: 20261214_baseline
Create Date: 2026-12-14
"""

from alembic import op
import sqlalchemy as sa


revision = '20261214_upgrade_schema'
down_revision = '20261214_baseline'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'resume_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('slug', sa.String(length=100), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('layout', sa.String(length=50), nullable=False),
        sa.Column('thumbnail_path', sa.String(length=500), nullable=True),
        sa.Column('config_json', sa.JSON(), nullable=False, server_default='{}'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
    )
    op.create_index(op.f('ix_resume_templates_slug'), 'resume_templates', ['slug'], unique=True)

    op.create_table(
        'job_descriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('student_id', sa.Integer(), nullable=False),
        sa.Column('resume_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=True),
        sa.Column('company', sa.String(length=255), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('extracted_keywords', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['student_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_job_descriptions_resume_id'), 'job_descriptions', ['resume_id'], unique=False)
    op.create_index(op.f('ix_job_descriptions_student_id'), 'job_descriptions', ['student_id'], unique=False)

    op.create_table(
        'ats_analyses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('student_id', sa.Integer(), nullable=False),
        sa.Column('resume_id', sa.Integer(), nullable=False),
        sa.Column('job_description_id', sa.Integer(), nullable=False),
        sa.Column('matched_keywords', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('missing_keywords', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('match_percentage', sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column('suggestions', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['job_description_id'], ['job_descriptions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['student_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_ats_analyses_job_description_id'), 'ats_analyses', ['job_description_id'], unique=False)
    op.create_index(op.f('ix_ats_analyses_resume_id'), 'ats_analyses', ['resume_id'], unique=False)
    op.create_index(op.f('ix_ats_analyses_student_id'), 'ats_analyses', ['student_id'], unique=False)

    op.create_table(
        'admins',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False, server_default='admin'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
    )
    op.create_index(op.f('ix_admins_user_id'), 'admins', ['user_id'], unique=True)

    op.create_table(
        'resume_versions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('resume_id', sa.Integer(), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('snapshot_json', sa.JSON(), nullable=False, server_default='{}'),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('resume_id', 'version_number', name='uq_resume_version'),
    )
    op.create_index(op.f('ix_resume_versions_resume_id'), 'resume_versions', ['resume_id'], unique=False)

    with op.batch_alter_table('users') as batch_op:
        batch_op.add_column(sa.Column('name', sa.String(length=120), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('profile_image', sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()))
    op.execute(sa.text("UPDATE users SET name = COALESCE(NULLIF(name, ''), username)"))
    op.execute(sa.text("INSERT INTO admins (user_id, role, is_active) SELECT id, 'admin', 1 FROM users WHERE role = 'admin'"))

    with op.batch_alter_table('resumes') as batch_op:
        batch_op.add_column(sa.Column('template_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('professional_headline', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('target_role', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('resume_type', sa.String(length=50), nullable=False, server_default='student'))
        batch_op.add_column(sa.Column('ats_score', sa.Numeric(precision=5, scale=2), nullable=True))
        batch_op.add_column(sa.Column('content_json', sa.JSON(), nullable=False, server_default='{}'))
        batch_op.add_column(sa.Column('section_order', sa.JSON(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('design_json', sa.JSON(), nullable=False, server_default='{}'))
        batch_op.create_foreign_key(
            'fk_resumes_template_id_resume_templates',
            'resume_templates',
            ['template_id'],
            ['id'],
            ondelete='SET NULL',
        )
        batch_op.create_index(op.f('ix_resumes_student_id'), ['student_id'], unique=False)
        batch_op.create_index(op.f('ix_resumes_template_id'), ['template_id'], unique=False)

    with op.batch_alter_table('education') as batch_op:
        batch_op.add_column(sa.Column('institution_name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('department', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('semester', sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column('start_year', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('end_year', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('cgpa_or_percentage', sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column('coursework', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('academic_achievements', sa.Text(), nullable=True))
        batch_op.create_index(op.f('ix_education_resume_id'), ['resume_id'], unique=False)
    op.execute(sa.text("UPDATE education SET institution_name = college_name"))

    with op.batch_alter_table('skills') as batch_op:
        batch_op.add_column(sa.Column('proficiency_level', sa.String(length=50), nullable=True))
        batch_op.create_index(op.f('ix_skills_resume_id'), ['resume_id'], unique=False)

    with op.batch_alter_table('projects') as batch_op:
        batch_op.add_column(sa.Column('project_name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('role', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('duration', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('contributions', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('outcomes', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('github_url', sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column('live_url', sa.String(length=500), nullable=True))
        batch_op.create_index(op.f('ix_projects_resume_id'), ['resume_id'], unique=False)
    op.execute(sa.text("UPDATE projects SET project_name = title, github_url = github, live_url = live_demo"))

    with op.batch_alter_table('experience') as batch_op:
        batch_op.add_column(sa.Column('company_name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('job_title', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('employment_type', sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column('responsibilities', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('achievements', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('technologies', sa.Text(), nullable=True))
        batch_op.create_index(op.f('ix_experience_resume_id'), ['resume_id'], unique=False)
    op.execute(sa.text("UPDATE experience SET company_name = company, job_title = role, responsibilities = description"))

    with op.batch_alter_table('certifications') as batch_op:
        batch_op.add_column(sa.Column('certification_name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('issuing_organization', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('credential_id', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('credential_url', sa.String(length=500), nullable=True))
        batch_op.create_index(op.f('ix_certifications_resume_id'), ['resume_id'], unique=False)
    op.execute(sa.text("UPDATE certifications SET certification_name = name, issuing_organization = issuer"))

    with op.batch_alter_table('achievements') as batch_op:
        batch_op.add_column(sa.Column('achievement_title', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('category', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('date', sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column('organization', sa.String(length=255), nullable=True))
        batch_op.create_index(op.f('ix_achievements_resume_id'), ['resume_id'], unique=False)
    op.execute(sa.text("UPDATE achievements SET achievement_title = title"))

    with op.batch_alter_table('chat_messages') as batch_op:
        batch_op.add_column(sa.Column('resume_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('conversation_id', sa.String(length=36), nullable=False, server_default='legacy'))
        batch_op.add_column(sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()))
        batch_op.create_foreign_key(
            'fk_chat_messages_resume_id_resumes',
            'resumes',
            ['resume_id'],
            ['id'],
            ondelete='SET NULL',
        )
        batch_op.create_index(op.f('ix_chat_messages_student_id'), ['student_id'], unique=False)
        batch_op.create_index(op.f('ix_chat_messages_resume_id'), ['resume_id'], unique=False)
        batch_op.create_index(op.f('ix_chat_messages_conversation_id'), ['conversation_id'], unique=False)

    with op.batch_alter_table('generated_files') as batch_op:
        batch_op.add_column(sa.Column('file_format', sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column('file_path', sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column('file_size', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('version_number', sa.Integer(), nullable=False, server_default='1'))
        batch_op.create_index(op.f('ix_generated_files_resume_id'), ['resume_id'], unique=False)

    with op.batch_alter_table('vector_metadata') as batch_op:
        batch_op.add_column(sa.Column('reference_type', sa.String(length=50), nullable=False, server_default='document'))
        batch_op.add_column(sa.Column('reference_id', sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                'embedding_model',
                sa.String(length=255),
                nullable=False,
                server_default='openai/text-embedding-3-small',
            )
        )
        batch_op.add_column(sa.Column('vector_database', sa.String(length=50), nullable=False, server_default='pinecone'))
        batch_op.create_index(op.f('ix_vector_metadata_reference_id'), ['reference_id'], unique=False)
    op.execute(sa.text("UPDATE vector_metadata SET reference_type = document_type, reference_id = document_reference"))


def downgrade():
    with op.batch_alter_table('vector_metadata') as batch_op:
        batch_op.drop_index(op.f('ix_vector_metadata_reference_id'))
        batch_op.drop_column('vector_database')
        batch_op.drop_column('embedding_model')
        batch_op.drop_column('reference_id')
        batch_op.drop_column('reference_type')

    with op.batch_alter_table('generated_files') as batch_op:
        batch_op.drop_index(op.f('ix_generated_files_resume_id'))
        batch_op.drop_column('version_number')
        batch_op.drop_column('file_size')
        batch_op.drop_column('file_path')
        batch_op.drop_column('file_format')

    with op.batch_alter_table('chat_messages') as batch_op:
        batch_op.drop_index(op.f('ix_chat_messages_conversation_id'))
        batch_op.drop_index(op.f('ix_chat_messages_resume_id'))
        batch_op.drop_index(op.f('ix_chat_messages_student_id'))
        batch_op.drop_constraint('fk_chat_messages_resume_id_resumes', type_='foreignkey')
        batch_op.drop_column('timestamp')
        batch_op.drop_column('conversation_id')
        batch_op.drop_column('resume_id')

    with op.batch_alter_table('achievements') as batch_op:
        batch_op.drop_index(op.f('ix_achievements_resume_id'))
        batch_op.drop_column('organization')
        batch_op.drop_column('date')
        batch_op.drop_column('category')
        batch_op.drop_column('achievement_title')

    with op.batch_alter_table('certifications') as batch_op:
        batch_op.drop_index(op.f('ix_certifications_resume_id'))
        batch_op.drop_column('credential_url')
        batch_op.drop_column('credential_id')
        batch_op.drop_column('issuing_organization')
        batch_op.drop_column('certification_name')

    with op.batch_alter_table('experience') as batch_op:
        batch_op.drop_index(op.f('ix_experience_resume_id'))
        batch_op.drop_column('technologies')
        batch_op.drop_column('achievements')
        batch_op.drop_column('responsibilities')
        batch_op.drop_column('employment_type')
        batch_op.drop_column('job_title')
        batch_op.drop_column('company_name')

    with op.batch_alter_table('projects') as batch_op:
        batch_op.drop_index(op.f('ix_projects_resume_id'))
        batch_op.drop_column('live_url')
        batch_op.drop_column('github_url')
        batch_op.drop_column('outcomes')
        batch_op.drop_column('contributions')
        batch_op.drop_column('duration')
        batch_op.drop_column('role')
        batch_op.drop_column('project_name')

    with op.batch_alter_table('skills') as batch_op:
        batch_op.drop_index(op.f('ix_skills_resume_id'))
        batch_op.drop_column('proficiency_level')

    with op.batch_alter_table('education') as batch_op:
        batch_op.drop_index(op.f('ix_education_resume_id'))
        batch_op.drop_column('academic_achievements')
        batch_op.drop_column('coursework')
        batch_op.drop_column('cgpa_or_percentage')
        batch_op.drop_column('end_year')
        batch_op.drop_column('start_year')
        batch_op.drop_column('semester')
        batch_op.drop_column('department')
        batch_op.drop_column('institution_name')

    with op.batch_alter_table('resumes') as batch_op:
        batch_op.drop_index(op.f('ix_resumes_template_id'))
        batch_op.drop_index(op.f('ix_resumes_student_id'))
        batch_op.drop_constraint('fk_resumes_template_id_resume_templates', type_='foreignkey')
        batch_op.drop_column('design_json')
        batch_op.drop_column('section_order')
        batch_op.drop_column('content_json')
        batch_op.drop_column('ats_score')
        batch_op.drop_column('resume_type')
        batch_op.drop_column('target_role')
        batch_op.drop_column('professional_headline')
        batch_op.drop_column('template_id')

    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_column('updated_at')
        batch_op.drop_column('is_active')
        batch_op.drop_column('profile_image')
        batch_op.drop_column('name')

    op.drop_index(op.f('ix_resume_versions_resume_id'), table_name='resume_versions')
    op.drop_table('resume_versions')
    op.drop_index(op.f('ix_admins_user_id'), table_name='admins')
    op.drop_table('admins')
    op.drop_index(op.f('ix_ats_analyses_student_id'), table_name='ats_analyses')
    op.drop_index(op.f('ix_ats_analyses_resume_id'), table_name='ats_analyses')
    op.drop_index(op.f('ix_ats_analyses_job_description_id'), table_name='ats_analyses')
    op.drop_table('ats_analyses')
    op.drop_index(op.f('ix_job_descriptions_student_id'), table_name='job_descriptions')
    op.drop_index(op.f('ix_job_descriptions_resume_id'), table_name='job_descriptions')
    op.drop_table('job_descriptions')
    op.drop_index(op.f('ix_resume_templates_slug'), table_name='resume_templates')
    op.drop_table('resume_templates')
