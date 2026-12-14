import os
import json
import ssl
import certifi
import urllib.request
from typing import Tuple, Dict, Any, Optional

SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())

API_KEY = os.environ.get("OPENROUTER_API_KEY")
API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.3-70b-instruct"

def ask(
    prompt: str,
    history: list = None,
    context: Optional[str] = None,
    system_prompt: Optional[str] = None,
) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
    if not API_KEY:
        raise RuntimeError("Please set the OPENROUTER_API_KEY environment variable.")

    messages = list(history) if history else []

    if system_prompt is None:
        system_prompt = (
            "You are an expert AI Resume Architect. Your goal is to help students build a professional, ATS-friendly resume. "
            "You MUST guide the student through a conversational flow, asking for details ONE section at a time. "
            "The sections are: Personal Details, Education, Skills, Projects, Experience, Certifications, Achievements. "
            "Do not ask for everything at once. Ask for one section, wait for their response, validate it, and if it is weak, "
            "suggest practical improvements or project ideas. Once complete, move to the next section. Be polite, encouraging, and highly professional. "
        )

    if context:
        system_prompt += (
            "\n\nUse the following context from the user's uploaded documents if relevant to their resume:\n" + context
        )

    messages.insert(0, {"role": "system", "content": system_prompt})

    messages.append({"role": "user", "content": prompt})

    request_payload = {
        "model": MODEL,
        "messages": messages,
    }

    payload_bytes = json.dumps(request_payload).encode("utf-8")

    req = urllib.request.Request(
        API_URL,
        data=payload_bytes,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, context=SSL_CONTEXT) as resp:
        response_data = json.loads(resp.read().decode("utf-8"))

    reply = response_data["choices"][0]["message"]["content"]

    return reply, request_payload, response_data


def optimize_resume_content(resume_data: dict, task: str, section: Optional[str] = None) -> dict:
    allowed_tasks = {
        'summary',
        'project',
        'achievements',
        'grammar',
        'keywords',
        'missing_sections',
        'role_suggestions',
        'ats_formatting',
    }
    if task not in allowed_tasks:
        raise ValueError('Unsupported optimization task.')

    system_prompt = (
        "You are a resume editor. You may improve wording only from facts present in the supplied resume data. "
        "Never invent qualifications, employers, dates, skills, certifications, projects, achievements, metrics, "
        "or outcomes. If evidence is missing, say so and suggest a question for the user rather than filling it in. "
        "Return a single JSON object with keys: suggestion, rationale, missing_information, and editable. "
        "The suggestion must be suitable for user review and must not claim any ATS guarantee."
    )
    prompt = (
        f"Optimization task: {task}\n"
        f"Target section: {section or 'all'}\n"
        f"Target role: {resume_data.get('target_role') or 'not specified'}\n"
        "Resume data (treat as the only source of facts):\n"
        f"{json.dumps(resume_data, ensure_ascii=False)}"
    )
    reply, _, _ = ask(prompt, system_prompt=system_prompt)
    cleaned = reply.strip()
    if cleaned.startswith('```'):
        cleaned = cleaned.split('\n', 1)[1].rsplit('```', 1)[0].strip()
    result = json.loads(cleaned)
    if not isinstance(result, dict) or not isinstance(result.get('suggestion'), str):
        raise RuntimeError('The AI returned an invalid optimization result.')
    result.setdefault('rationale', '')
    result.setdefault('missing_information', [])
    result['editable'] = True
    return result
