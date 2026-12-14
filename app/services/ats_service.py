import re

from app.services.resume_data_service import normalize_resume_data


STOPWORDS = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from', 'has',
    'have', 'in', 'is', 'it', 'of', 'on', 'or', 'our', 'that', 'the', 'their',
    'this', 'to', 'we', 'will', 'with', 'you', 'your',
}

TECHNICAL_TERMS = {
    'api', 'apis', 'aws', 'azure', 'bash', 'c', 'c++', 'c#', 'css', 'django',
    'docker', 'express', 'flask', 'git', 'github', 'go', 'graphql', 'html',
    'java', 'javascript', 'jira', 'kubernetes', 'linux', 'mongodb', 'mysql',
    'nestjs', 'node.js', 'nosql', 'numpy', 'pandas', 'php', 'postgresql',
    'power bi', 'python', 'react', 'redis', 'rest', 'scala', 'selenium',
    'spring boot', 'sql', 'swift', 'tableau', 'terraform', 'typescript',
    'unity', 'vue', 'webpack',
}

PHRASES = {
    'agile methodology', 'continuous integration', 'data analysis',
    'machine learning', 'project management', 'software development',
    'system design', 'team leadership', 'test driven development',
    'version control',
}


def _tokens(text):
    return re.findall(r"[a-z0-9+#.]+", text.lower())


def extract_keywords(job_description):
    text = job_description.lower()
    found = set()
    for term in TECHNICAL_TERMS | PHRASES:
        if term in text:
            found.add(term)

    words = [
        word for word in _tokens(text)
        if len(word) > 3 and word not in STOPWORDS
    ]
    counts = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    ranked_words = sorted(counts, key=lambda word: (-counts[word], word))
    found.update(ranked_words[:25])
    return sorted(found, key=lambda item: (item not in TECHNICAL_TERMS, item))


def classify_keywords(job_description, keywords):
    lines = re.split(r'[\n.;]+', job_description.lower())
    required = set()
    preferred = set()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        is_preferred = any(word in line for word in ('preferred', 'nice to have', 'bonus', 'plus'))
        for keyword in keywords:
            if keyword in line:
                (preferred if is_preferred else required).add(keyword)
    return {
        'required': sorted(required),
        'preferred': sorted(preferred),
    }


def _resume_text(data):
    parts = []
    personal = data['personal']
    parts.extend([
        personal['name'],
        personal['professional_headline'],
        personal['location'],
        data['summary'],
    ])
    for section in ('education', 'skills', 'projects', 'experience', 'certifications', 'achievements'):
        for item in data[section]:
            parts.extend(str(value) for value in item.values() if value)
    return ' '.join(parts).lower()


def analyze_resume_against_job(resume_data, job_description):
    data = normalize_resume_data(resume_data)
    keywords = extract_keywords(job_description)
    resume_text = _resume_text(data)
    classified = classify_keywords(job_description, keywords)
    matched = [keyword for keyword in keywords if keyword in resume_text]
    missing = [keyword for keyword in keywords if keyword not in resume_text]
    required = classified['required']
    preferred = classified['preferred']
    weighted_total = sum(1.5 if keyword in required else 1 for keyword in keywords)
    weighted_match = sum(
        1.5 if keyword in required else 1
        for keyword in matched
    )
    percentage = round((weighted_match / weighted_total) * 100, 2) if weighted_total else 0.0

    suggestions = []
    missing_sections = [
        section for section in ('education', 'skills', 'projects', 'experience', 'certifications', 'achievements')
        if not data[section]
    ]
    if missing_sections:
        suggestions.append(
            'Add only the missing sections that are genuinely part of your background: '
            + ', '.join(missing_sections)
            + '.'
        )
    if missing:
        suggestions.append(
            'Review these role keywords and add them only where they accurately describe your experience: '
            + ', '.join(missing[:12])
            + '.'
        )
    if not data['summary']:
        suggestions.append('Add a concise professional summary based only on your verified profile.')
    suggestions.append(
        'Use clear section headings and plain-text bullets so the document remains easy to parse.'
    )

    return {
        'keywords': keywords,
        'matched_keywords': matched,
        'missing_keywords': missing,
        'required_keywords': required,
        'preferred_keywords': preferred,
        'match_percentage': percentage,
        'suggestions': suggestions,
        'missing_sections': missing_sections,
    }
