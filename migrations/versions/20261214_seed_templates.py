"""Seed ten distinct CNP EXPORT resume templates.

Revision ID: 20261214_seed_templates
Revises: 20261214_upgrade_schema
Create Date: 2026-12-14
"""

from alembic import op
import sqlalchemy as sa


revision = '20261214_seed_templates'
down_revision = '20261214_upgrade_schema'
branch_labels = None
depends_on = None


TEMPLATES = [
    {
        'slug': 'executive-pro',
        'name': 'Executive Pro',
        'description': 'Leadership-focused hierarchy with a structured executive summary.',
        'layout': 'executive',
        'config_json': {'accent': '#123b5d', 'font': 'Georgia', 'columns': 2},
    },
    {
        'slug': 'minimalist',
        'name': 'Minimalist',
        'description': 'Quiet, spacious typography with a restrained information hierarchy.',
        'layout': 'minimalist',
        'config_json': {'accent': '#1f2937', 'font': 'Inter', 'columns': 1},
    },
    {
        'slug': 'modern-tech',
        'name': 'Modern Tech',
        'description': 'A crisp technical profile with compact skills and project emphasis.',
        'layout': 'modern-tech',
        'config_json': {'accent': '#2563eb', 'font': 'Inter', 'columns': 2},
    },
    {
        'slug': 'ats-classic',
        'name': 'ATS Classic',
        'description': 'Conventional single-column structure optimized for parsing clarity.',
        'layout': 'ats-classic',
        'config_json': {'accent': '#111827', 'font': 'Arial', 'columns': 1},
    },
    {
        'slug': 'harvard-professional',
        'name': 'Harvard Professional',
        'description': 'Traditional academic and professional formatting with strong alignment.',
        'layout': 'harvard',
        'config_json': {'accent': '#7f1d1d', 'font': 'Georgia', 'columns': 1},
    },
    {
        'slug': 'creative-edge',
        'name': 'Creative Edge',
        'description': 'A bold editorial side rail for creative and multidisciplinary roles.',
        'layout': 'creative',
        'config_json': {'accent': '#7c3aed', 'font': 'Manrope', 'columns': 2},
    },
    {
        'slug': 'nextgen-developer',
        'name': 'NextGen Developer',
        'description': 'A developer-oriented grid with strong technology and project treatment.',
        'layout': 'developer',
        'config_json': {'accent': '#0f766e', 'font': 'Manrope', 'columns': 2},
    },
    {
        'slug': 'career-starter',
        'name': 'Career Starter',
        'description': 'Approachable structure that prioritizes education and early achievements.',
        'layout': 'starter',
        'config_json': {'accent': '#0369a1', 'font': 'Inter', 'columns': 1},
    },
    {
        'slug': 'elite-professional',
        'name': 'Elite Professional',
        'description': 'Premium spacing and refined typography for experienced professionals.',
        'layout': 'elite',
        'config_json': {'accent': '#1c1917', 'font': 'Georgia', 'columns': 2},
    },
    {
        'slug': 'global-standard',
        'name': 'Global Standard',
        'description': 'Balanced international layout with clear, portable section semantics.',
        'layout': 'global',
        'config_json': {'accent': '#155e75', 'font': 'Arial', 'columns': 2},
    },
]


def upgrade():
    templates = sa.table(
        'resume_templates',
        sa.column('slug', sa.String()),
        sa.column('name', sa.String()),
        sa.column('description', sa.Text()),
        sa.column('layout', sa.String()),
        sa.column('config_json', sa.JSON()),
        sa.column('is_active', sa.Boolean()),
    )
    op.bulk_insert(templates, [
        {
            **template,
            'is_active': True,
        }
        for template in TEMPLATES
    ])


def downgrade():
    op.execute(
        sa.text(
            "DELETE FROM resume_templates WHERE slug IN "
            "('executive-pro', 'minimalist', 'modern-tech', 'ats-classic', "
            "'harvard-professional', 'creative-edge', 'nextgen-developer', "
            "'career-starter', 'elite-professional', 'global-standard')"
        )
    )
