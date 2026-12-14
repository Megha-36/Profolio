# ER Diagram Document

## 1. Project Overview
The Resume Builder Application is an AI-powered platform designed to assist students in generating professional, ATS-optimized resumes through an interactive chatbot interface. The system manages user data, multi-version resumes, chat histories, generated documents (PDF/DOCX), and vector embeddings for semantic search and retrieval.

## 2. Database Entities
The system comprises the following primary entities:
- **Student**: Represents the users of the application.
- **Resume**: Represents the resumes created by students.
- **Chat History**: Logs the conversational interactions between the student and the AI chatbot.
- **Education, Skills, Projects, Experience, Certifications, Achievements**: Entities that store specific sections of a resume.
- **Generated Files**: Stores metadata about the generated PDF and Word documents.
- **Vector Metadata**: Maps vector embeddings stored in the FAISS database to their corresponding source data.
- **Admin**: System administrators who manage users and oversee the platform.

## 3. Relationships and Cardinality
- **Student (1) to Resume (Many)**: A student can create multiple versions of a resume.
- **Student (1) to Chat History (Many)**: A student can have multiple chat messages/sessions.
- **Resume (1) to Education/Skills/Projects/Experience/Certifications/Achievements (Many)**: Each resume can contain multiple entries for these sections.
- **Resume (1) to Generated Files (1 or Many)**: A resume can have generated PDF and DOCX files.
- **Resume/Chat History/Generated Files (1) to Vector Metadata (Many)**: Content from these entities is embedded and stored in the vector database.

## 4. Complete ER Diagram

```mermaid
erDiagram
    STUDENT ||--o{ RESUME : "creates"
    STUDENT ||--o{ CHAT_HISTORY : "has"
    RESUME ||--o{ EDUCATION : "contains"
    RESUME ||--o{ SKILLS : "contains"
    RESUME ||--o{ PROJECTS : "contains"
    RESUME ||--o{ EXPERIENCE : "contains"
    RESUME ||--o{ CERTIFICATIONS : "contains"
    RESUME ||--o{ ACHIEVEMENTS : "contains"
    RESUME ||--|| GENERATED_FILES : "generates"
    RESUME ||--o{ VECTOR_METADATA : "embedded_as"
    CHAT_HISTORY ||--o{ VECTOR_METADATA : "embedded_as"
    GENERATED_FILES ||--o{ VECTOR_METADATA : "embedded_as"
    
    STUDENT {
        uuid student_id PK
        string full_name
        string email
        string password_hash
        timestamp created_at
    }
    
    RESUME {
        uuid resume_id PK
        uuid student_id FK
        string title
        text summary
        timestamp created_date
        timestamp updated_date
        string status
    }
    
    CHAT_HISTORY {
        uuid chat_id PK
        uuid student_id FK
        string role
        text message
        timestamp timestamp
        uuid conversation_id
    }
    
    GENERATED_FILES {
        uuid file_id PK
        uuid resume_id FK
        string pdf_path
        string word_path
        timestamp generated_at
    }
    
    VECTOR_METADATA {
        uuid vector_id PK
        string document_type
        uuid document_reference
        string embedding_id
        string faiss_index
        timestamp created_at
    }
    
    ADMIN {
        uuid admin_id PK
        string email
        string password_hash
    }
```

## 5. Relationship Explanation
- **Primary Keys**: Every entity has a unique identifier (e.g., `student_id`, `resume_id`) acting as the Primary Key (PK).
- **Foreign Keys**: 
  - `student_id` in `RESUME` and `CHAT_HISTORY` links back to the `STUDENT`.
  - `resume_id` in `EDUCATION`, `SKILLS`, `PROJECTS`, and `GENERATED_FILES` links those records to a specific `RESUME`.
  - `document_reference` in `VECTOR_METADATA` is a polymorphic foreign key that can link to a resume, a chat message, or a generated file.
