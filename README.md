# CNP EXPORT

**Your Profile. Your Skills. Your Next Opportunity.**

CNP EXPORT is a Flask-based AI resume builder with a live editor, ten distinct templates,
job-description analysis, approved AI improvements, four export formats, and role-protected
administration.

## Requirements

- Python 3.11+
- OpenRouter API key
- Pinecone API key

The active vector database is **Pinecone**. The ChromaDB and FAISS files in this repository
are standalone legacy artifacts and are not used by the application.

## Setup

```powershell
cd D:\Projects\Resume_App
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholders:

```dotenv
SECRET_KEY="replace-with-a-long-random-secret"
OPENROUTER_API_KEY="your-openrouter-api-key"
PINECONE_API_KEY="your-pinecone-api-key"
```

Never commit `.env` or API keys.

## Database migrations

For a fresh database:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
```

For an existing database created by the original project:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db stamp 20261214_baseline
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
```

The existing database is migrated additively and existing records are preserved.

## Run

```powershell
.\.venv\Scripts\python.exe run.py
```

Open `http://127.0.0.1:5000`.

## Production deployment

The repository includes a Dockerfile and docker-compose configuration with PostgreSQL.
Create a `.env` file containing strong secrets and run:

```powershell
docker compose up --build
```

The application runs behind Gunicorn on port 8000. Set `SESSION_COOKIE_SECURE=true`
when serving through HTTPS. Set `S3_BUCKET` and AWS credentials to use S3 object
storage; otherwise generated files use the mounted local storage volumes.

The database URL supports PostgreSQL or another SQLAlchemy-compatible database:

```dotenv
DATABASE_URL="postgresql://user:password@host:5432/cnp_export"
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Main workflows

- Register or sign in.
- Create a resume or start from a template.
- Set a profile type and target role, then edit and reorder resume sections with autosave and live preview.
- Customize the template, font, and accent color without changing resume content.
- Analyze a job description and review matched or missing keywords.
- Generate AI suggestions and explicitly approve edits before saving.
- Export PDF, DOCX, TXT, or HTML with the selected section order and template styling.
- Manage saved resumes from My Resumes.
- Admin users can review and delete records from `/admin/dashboard`.
