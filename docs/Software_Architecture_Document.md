# Software Architecture Document (SAD)

## 1. Purpose
This document defines the software architecture for the Resume Builder system. It acts as the master blueprint for implementation and describes the major components, responsibilities, interaction flow, and deployment structure.

## 2. System Goals
The application should:
- provide a secure student and admin experience
- enable conversational resume generation using AI
- generate professional PDF and DOCX outputs
- support semantic retrieval using vector embeddings
- maintain structured data and metadata in a reliable storage layer
- allow admin oversight and management of records

## 3. High-Level Architecture

```text
Client / Browser
      │
      ▼
Web Application
      │
      ├── Authentication Module
      ├── Resume Builder Module
      ├── Chat Module
      ├── File Generation Module
      ├── Admin Module
      └── Vector Retrieval Module
      │
      ▼
Backend Services
      │
      ├── Flask Application
      ├── REST API Layer
      ├── Business Logic Layer
      ├── Database Access Layer
      └── Vector Store Connector
      │
      ├── Relational Database
      ├── FAISS Vector Database
      └── File Storage
```

## 4. Proposed Folder Structure

```text
resume_app/
│
├── app/
│   ├── __init__.py
│   ├── auth/
│   ├── admin/
│   ├── resume/
│   ├── chat/
│   ├── files/
│   ├── embeddings/
│   ├── models/
│   ├── services/
│   └── templates/
│
├── static/
│   ├── css/
│   ├── js/
│   └── uploads/
│
├── docs/
│
├── tests/
│
├── requirements.txt
└── run.py
```

## 5. Flask Blueprint Architecture
The application should be organized into blueprints for separation of concerns.

### Suggested Blueprints
- auth_blueprint: login, registration, logout
- resume_blueprint: resume creation, editing, preview
- chat_blueprint: conversation and AI prompts
- admin_blueprint: admin dashboard and management views
- file_blueprint: PDF/DOCX generation and download
- embedding_blueprint: vector storage and retrieval

## 6. API Endpoints
Suggested API structure:

### Authentication
- POST /auth/register
- POST /auth/login
- POST /auth/logout

### Resume Management
- GET /resumes
- POST /resumes
- GET /resumes/<id>
- PUT /resumes/<id>
- DELETE /resumes/<id>

### Chat
- POST /chat/start
- POST /chat/message
- GET /chat/history

### Files
- POST /files/generate-pdf
- POST /files/generate-docx
- GET /files/<id>
- POST /files/download

### Admin
- GET /admin/students
- GET /admin/resumes
- GET /admin/chats
- GET /admin/files
- DELETE /admin/records/<id>

### Embeddings
- POST /embeddings/index
- GET /embeddings/search
- DELETE /embeddings/<id>

## 7. Authentication Flow
1. User submits credentials.
2. Backend validates input.
3. Password is verified using hashed storage.
4. Session token or secure cookie is created.
5. User is redirected to their dashboard.
6. Role-based access controls authorize student or admin operations.

## 8. FAISS Integration
FAISS is used for semantic similarity and retrieval tasks.

### Responsibilities
- receive embeddings from resume content, chat messages, or documents
- store vectors in an index namespace
- retrieve similar items for AI context generation
- support semantic resume search and recommendation flows

### Storage Pattern
- each embedding is linked to metadata stored in the relational database
- FAISS stores vector representations only
- relational storage provides the business context

## 9. PDF Generation Pipeline
1. Resume content is compiled from structured data.
2. The content is formatted into a professional layout.
3. A PDF renderer or document library generates the file.
4. The file is stored in persistent storage.
5. Metadata is saved in the GeneratedFile table.

## 10. RAG Workflow
The system can use retrieval-augmented generation for higher-quality responses.

```text
User Query
   ↓
Retrieve relevant context from FAISS
   ↓
Fetch supporting metadata from relational DB
   ↓
Compose prompt for AI model
   ↓
Generate improved response
```

## 11. Frontend Architecture
The frontend should be organized around reusable UI components:
- authentication pages
- dashboard views
- resume editor view
- chat interface
- file preview/download panel
- admin management views

## 12. Storage Layout
- relational database for business records
- FAISS for embeddings and semantic similarity
- filesystem or object storage for generated files
- configuration files for secrets and environment settings

## 13. Deployment Architecture
Suggested deployment approach:
- backend hosted on a web server or container platform
- database hosted separately with backups and monitoring
- file storage hosted in a durable storage service
- environment variables for secrets and model configuration
- logging and error monitoring enabled for production

## 14. Implementation Notes
- Keep business logic in service modules rather than route handlers.
- Use blueprints to separate responsibilities.
- Keep embedding logic isolated from UI code.
- Ensure secure configuration and safe file handling.
- Maintain clear metadata linking among files, resumes, and embeddings.
