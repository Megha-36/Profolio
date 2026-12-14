# Software Architecture Document (SAD)

## 1. Introduction
This document defines the overarching architectural patterns, structure, and pipelines for the Resume Builder application. It serves as the master blueprint guiding the implementation phase.

---

## 2. System Architecture Overview
The application follows a standard modular web application architecture:
- **Frontend**: HTML/CSS/JS (Jinja2 Templates or decoupled SPA).
- **Backend**: Python / Flask serving RESTful APIs.
- **Database**: PostgreSQL (Relational) + FAISS (Vector).
- **AI/LLM**: OpenRouter API (Llama 3.3).

---

## 3. Folder Structure
A recommended modular Flask structure using Blueprints:

```text
Resume_App/
│
├── app/                        # Application Package
│   ├── __init__.py             # Flask App Factory
│   ├── config.py               # Application Configs
│   │
│   ├── models/                 # Database Models (SQLAlchemy)
│   │   ├── student.py
│   │   ├── resume.py
│   │   └── chat.py
│   │
│   ├── routes/                 # Flask Blueprints
│   │   ├── auth.py             # Authentication Routes
│   │   ├── chat.py             # AI Chatbot Routes
│   │   ├── resume.py           # Resume Management & Export
│   │   └── admin.py            # Admin Dashboard Routes
│   │
│   ├── services/               # Core Business Logic
│   │   ├── llm_service.py      # OpenRouter API wrapper
│   │   ├── rag_service.py      # FAISS and Embedding logic
│   │   └── document_service.py # PDF/DOCX generation
│   │
│   ├── templates/              # HTML Templates
│   └── static/                 # CSS, JS, Images
│
├── docs/                       # Project Documentation
├── migrations/                 # Alembic DB Migrations
├── requirements.txt            # Python Dependencies
└── run.py                      # Application Entry Point
```

---

## 4. Flask Blueprint Architecture
To maintain separation of concerns, the app is split into Blueprints:
1. **Auth Blueprint** (`/auth`): Handles login, register, logout, and session tokens.
2. **Chat Blueprint** (`/chat`): Handles sending messages to the LLM and retrieving context via RAG.
3. **Resume Blueprint** (`/resume`): Handles saving resume data, versioning, and triggering document generation.
4. **Admin Blueprint** (`/admin`): Secured endpoints for viewing system metrics and managing data.

---

## 5. API Endpoints (Examples)

**Authentication:**
- `POST /auth/register`
- `POST /auth/login`

**Chat & RAG:**
- `POST /chat/message` - Sends a message to the AI, returns response.
- `GET /chat/history/<session_id>` - Gets past messages.

**Resumes:**
- `POST /resume/generate` - Builds a resume from chat context.
- `GET /resume/<id>` - Retrieves resume data.
- `GET /resume/<id>/download/pdf` - Generates and downloads PDF.

---

## 6. Document Generation Pipeline
When a user requests a finalized resume:
1. **Data Gathering**: Retrieve structured resume data from PostgreSQL.
2. **Template Hydration**: Inject data into a predefined Jinja2 HTML template (for PDF) or a `python-docx` object (for Word).
3. **Conversion**:
   - **PDF**: Use `WeasyPrint` or `pdfkit` to convert the rendered HTML into a PDF.
   - **DOCX**: Save the `python-docx` document to disk.
4. **Storage**: Save files to a local `outputs/` directory or an S3 bucket.
5. **Tracking**: Update the `Generated Files` table with file paths.

---

## 7. FAISS Integration & RAG Workflow
1. **Embedding**: When chat messages or resumes are saved, the `rag_service` batches text and sends it to the Embedding API (e.g., OpenRouter `text-embedding-3-small`).
2. **Indexing**: Returned vectors are added to the local FAISS index (`faiss.IndexFlatL2` or similar).
3. **Metadata Mapping**: A record is created in the PostgreSQL `Vector Database Metadata` table linking the FAISS ID to the relational data.
4. **Retrieval**: On a new chat query, the query is embedded, FAISS is searched for nearest neighbors, and relevant past chats/documents are fetched via metadata IDs and injected into the LLM prompt.

---

## 8. Deployment Architecture
- **Web Server**: Gunicorn running the Flask app.
- **Reverse Proxy**: Nginx to handle SSL and static files.
- **Database Server**: PostgreSQL instance (e.g., AWS RDS).
- **Vector Store**: FAISS index persisted to a mounted volume or synchronized with cloud storage.
- **Environment**: Dockerized containers for consistent deployment across environments.
