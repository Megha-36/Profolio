import re
from datetime import date
from urllib.parse import urlparse


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[+()0-9\s.-]{7,20}$")
DEFAULT_SECTION_ORDER = [
    'personal',
    'summary',
    'education',
    'skills',
    'projects',
    'experience',
    'certifications',
    'achievements',
]


def empty_resume_data() -> dict:
    return {
        'personal': {
            'name': '',
            'email': '',
            'phone': '',
            'location': '',
            'linkedin': '',
            'github': '',
            'website': '',
            'profile_image': '',
        },
        'summary': '',
        'education': [],
        'skills': [],
        'projects': [],
        'experience': [],
        'certifications': [],
        'achievements': [],
    }


def _clean(value, limit=1000):
    if value is None:
        return ''
    return str(value).strip()[:limit]


def _valid_url(value):
    if not value:
        return True
    parsed = urlparse(value)
    return parsed.scheme in {'http', 'https'} and bool(parsed.netloc)


def _valid_date(value):
    if not value:
        return True
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def normalize_resume_data(raw_data=None) -> dict:
    raw_data = raw_data if isinstance(raw_data, dict) else {}
    data = empty_resume_data()

    personal = raw_data.get('personal') or raw_data.get('personal_details') or {}
    if isinstance(personal, dict):
        data['personal'] = {
            'name': _clean(personal.get('name'), 120),
            'professional_headline': _clean(personal.get('professional_headline'), 255),
            'email': _clean(personal.get('email'), 120),
            'phone': _clean(personal.get('phone'), 30),
            'location': _clean(personal.get('location'), 255),
            'linkedin': _clean(personal.get('linkedin'), 500),
            'github': _clean(personal.get('github'), 500),
            'website': _clean(personal.get('website'), 500),
            'profile_image': _clean(personal.get('profile_image'), 500),
        }

    data['summary'] = _clean(raw_data.get('summary'), 2000)

    field_map = {
        'education': {
            'institution_name': ('institution_name', 'institution', 'college_name'),
            'degree': ('degree',),
            'department': ('department',),
            'semester': ('semester',),
            'start_year': ('start_year',),
            'end_year': ('end_year',),
            'cgpa_or_percentage': ('cgpa_or_percentage', 'cgpa'),
            'coursework': ('coursework',),
            'academic_achievements': ('academic_achievements',),
        },
        'skills': {
            'skill_name': ('skill_name', 'name'),
            'skill_category': ('skill_category', 'category'),
            'proficiency_level': ('proficiency_level',),
        },
        'projects': {
            'project_name': ('project_name', 'title', 'name'),
            'description': ('description',),
            'role': ('role',),
            'duration': ('duration',),
            'technologies': ('technologies',),
            'contributions': ('contributions',),
            'outcomes': ('outcomes',),
            'github_url': ('github_url', 'github'),
            'live_url': ('live_url', 'live_demo'),
        },
        'experience': {
            'company_name': ('company_name', 'company'),
            'job_title': ('job_title', 'title', 'role'),
            'employment_type': ('employment_type',),
            'start_date': ('start_date',),
            'end_date': ('end_date',),
            'responsibilities': ('responsibilities', 'description'),
            'achievements': ('achievements',),
            'technologies': ('technologies',),
        },
        'certifications': {
            'certification_name': ('certification_name', 'name'),
            'issuing_organization': ('issuing_organization', 'issuer'),
            'issue_date': ('issue_date', 'date'),
            'credential_id': ('credential_id',),
            'credential_url': ('credential_url',),
        },
        'achievements': {
            'achievement_title': ('achievement_title', 'title'),
            'description': ('description',),
            'category': ('category',),
            'date': ('date',),
            'organization': ('organization',),
        },
    }

    for section, fields in field_map.items():
        entries = raw_data.get(section) or []
        if isinstance(entries, str):
            entries = [item.strip() for item in entries.split(',') if item.strip()]
        if not isinstance(entries, list):
            entries = []

        normalized_entries = []
        for entry in entries:
            if not isinstance(entry, dict):
                if section == 'skills' and isinstance(entry, str):
                    entry = {'skill_name': entry}
                else:
                    continue

            normalized = {}
            for target, aliases in fields.items():
                value = next((entry.get(alias) for alias in aliases if entry.get(alias) is not None), '')
                limit = 500 if target in {'description', 'responsibilities', 'achievements', 'contributions', 'outcomes', 'coursework', 'academic_achievements'} else 255
                normalized[target] = _clean(value, limit)
            normalized_entries.append(normalized)
        data[section] = normalized_entries

    return data


def validate_resume_data(data: dict) -> list:
    errors = []
    personal = data.get('personal') or {}
    email = personal.get('email', '')
    phone = personal.get('phone', '')

    if email and not EMAIL_RE.fullmatch(email):
        errors.append('Personal email is invalid.')
    if phone and not PHONE_RE.fullmatch(phone):
        errors.append('Personal phone number is invalid.')

    for key in ('linkedin', 'github', 'website'):
        if not _valid_url(personal.get(key, '')):
            errors.append(f'Personal {key} URL is invalid.')

    for index, experience in enumerate(data.get('experience') or [], 1):
        for key in ('start_date', 'end_date'):
            if not _valid_date(experience.get(key, '')):
                errors.append(f'Experience {index} {key.replace("_", " ")} must use YYYY-MM-DD.')
        if experience.get('start_date') and experience.get('end_date'):
            if experience['start_date'] > experience['end_date']:
                errors.append(f'Experience {index} end date cannot be before its start date.')

    for index, certification in enumerate(data.get('certifications') or [], 1):
        if not _valid_url(certification.get('credential_url', '')):
            errors.append(f'Certification {index} credential URL is invalid.')
        if certification.get('issue_date') and not _valid_date(certification['issue_date']):
            errors.append(f'Certification {index} issue date must use YYYY-MM-DD.')

    for index, project in enumerate(data.get('projects') or [], 1):
        for key in ('github_url', 'live_url'):
            if not _valid_url(project.get(key, '')):
                errors.append(f'Project {index} {key.replace("_", " ")} is invalid.')

    for index, achievement in enumerate(data.get('achievements') or [], 1):
        if achievement.get('date') and not _valid_date(achievement['date']):
            errors.append(f'Achievement {index} date must use YYYY-MM-DD.')

    return errors


def resume_completeness(data):
    data = normalize_resume_data(data)
    checks = [
        bool(data['personal']['name']),
        bool(data['personal']['email']),
        bool(data['summary']),
        bool(data['skills']),
        bool(data['education']),
        bool(data['projects'] or data['experience']),
    ]
    recommended = {
        'professional_headline': bool(data['personal']['professional_headline']),
        'summary': bool(data['summary']),
        'education': bool(data['education']),
        'skills': bool(data['skills']),
        'projects': bool(data['projects']),
        'experience': bool(data['experience']),
        'certifications': bool(data['certifications']),
        'achievements': bool(data['achievements']),
    }
    missing = [key for key, present in recommended.items() if not present]
    return {
        'percentage': round((sum(checks) / len(checks)) * 100),
        'missing_recommended_sections': missing,
    }


def persist_resume_sections(resume, data):
    from app.models.achievement import Achievement
    from app.models.certification import Certification
    from app.models.education import Education
    from app.models.experience import Experience
    from app.models.project import Project
    from app.models.skill import Skill

    resume.education.clear()
    resume.skills.clear()
    resume.projects.clear()
    resume.experience.clear()
    resume.certifications.clear()
    resume.achievements.clear()

    for item in data['education']:
        resume.education.append(Education(
            institution_name=item['institution_name'],
            college_name=item['institution_name'],
            degree=item['degree'],
            department=item['department'],
            semester=item['semester'],
            start_year=int(item['start_year']) if item['start_year'].isdigit() else None,
            end_year=int(item['end_year']) if item['end_year'].isdigit() else None,
            cgpa_or_percentage=item['cgpa_or_percentage'],
            coursework=item['coursework'],
            academic_achievements=item['academic_achievements'],
        ))

    for item in data['skills']:
        resume.skills.append(Skill(
            skill_name=item['skill_name'],
            skill_category=item['skill_category'] or 'Technical',
            proficiency_level=item['proficiency_level'],
        ))

    for item in data['projects']:
        resume.projects.append(Project(
            project_name=item['project_name'],
            title=item['project_name'],
            description=item['description'],
            role=item['role'],
            duration=item['duration'],
            technologies=item['technologies'],
            contributions=item['contributions'],
            outcomes=item['outcomes'],
            github_url=item['github_url'],
            github=item['github_url'],
            live_url=item['live_url'],
            live_demo=item['live_url'],
        ))

    for item in data['experience']:
        resume.experience.append(Experience(
            company_name=item['company_name'],
            company=item['company_name'],
            job_title=item['job_title'],
            role=item['job_title'],
            employment_type=item['employment_type'],
            responsibilities=item['responsibilities'],
            description=item['responsibilities'],
            achievements=item['achievements'],
            technologies=item['technologies'],
            start_date=item['start_date'],
            end_date=item['end_date'],
        ))

    for item in data['certifications']:
        resume.certifications.append(Certification(
            certification_name=item['certification_name'],
            name=item['certification_name'],
            issuing_organization=item['issuing_organization'],
            issuer=item['issuing_organization'],
            issue_date=item['issue_date'],
            credential_id=item['credential_id'],
            credential_url=item['credential_url'],
        ))

    for item in data['achievements']:
        resume.achievements.append(Achievement(
            achievement_title=item['achievement_title'],
            title=item['achievement_title'],
            description=item['description'],
            category=item['category'],
            date=item['date'],
            organization=item['organization'],
        ))
