# Database Design Document

## 1. Introduction
This document defines the database architecture for the Resume Builder application. The database layer is designed to support both structured relational data and vector-based semantic search. The system uses a relational database for transactional data and a vector database for AI-powered retrieval and similarity search.

## 2. Purpose of the Database
The database exists to:
- store student and admin account information
- store resume content and supporting sections
- preserve chat history and AI interaction records
- store generated PDF and DOCX file metadata
- support embedding generation and semantic retrieval
- enable analytics and administrative review

## 3. Database Type
The system uses a hybrid storage model:

- Relational Database: PostgreSQL or MySQL
- Vector Database: FAISS
- File Storage: local filesystem or cloud object storage

This combination supports:
- structured relational storage
- fast semantic similarity retrieval
- file persistence for generated resumes

## 4. Database Architecture

```text
Application Layer
      │
      ▼
Relational Database
  - Student
  - Resume
  - Education
  - Skills
  - Projects
  - Experience
  - Certifications
  - Achievements
  - ChatHistory
  - GeneratedFile

Vector Database
  - FAISS Index
  - Embeddings
  - Metadata
```

## 5. Tables

### 5.1 Student Table
| Column | Type | Description |
|---|---|---|
| student_id | UUID / INT | Primary key |
| full_name | VARCHAR | Student full name |
| email | VARCHAR | Unique login email |
| password_hash | VARCHAR | Encrypted password |
| created_at | TIMESTAMP | Account creation time |
| updated_at | TIMESTAMP | Last update time |

### 5.2 Admin Table
| Column | Type | Description |
|---|---|---|
| admin_id | UUID / INT | Primary key |
| username | VARCHAR | Admin username |
| password_hash | VARCHAR | Encrypted password |
| created_at | TIMESTAMP | Account creation time |

### 5.3 Resume Table
| Column | Type | Description |
|---|---|---|
| resume_id | UUID / INT | Primary key |
| student_id | UUID / INT | Foreign key to Student |
| title | VARCHAR | Resume title |
| summary | TEXT | Resume summary |
| ats_score | INT | ATS readiness score |
| status | VARCHAR | Draft / Completed / Archived |
| created_at | TIMESTAMP | Creation time |
| updated_at | TIMESTAMP | Last update time |

### 5.4 Education Table
| Column | Type | Description |
|---|---|---|
| education_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| institution_name | VARCHAR | University / college |
| degree | VARCHAR | Degree title |
| field_of_study | VARCHAR | Major or specialization |
| start_date | DATE | Start date |
| end_date | DATE | End date |
| cgpa | DECIMAL | Grade point average |

### 5.5 Skills Table
| Column | Type | Description |
|---|---|---|
| skill_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| skill_name | VARCHAR | Skill title |
| skill_category | VARCHAR | Technical / Soft / Tool |

### 5.6 Projects Table
| Column | Type | Description |
|---|---|---|
| project_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| title | VARCHAR | Project title |
| description | TEXT | Project description |
| technologies | TEXT | Used technologies |
| github_url | VARCHAR | GitHub link |
| live_demo_url | VARCHAR | Live demo link |

### 5.7 Experience Table
| Column | Type | Description |
|---|---|---|
| experience_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| company_name | VARCHAR | Employer name |
| role | VARCHAR | Job title |
| start_date | DATE | Start date |
| end_date | DATE | End date |
| description | TEXT | Job responsibilities |

### 5.8 Certifications Table
| Column | Type | Description |
|---|---|---|
| certification_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| title | VARCHAR | Certification title |
| issuer | VARCHAR | Issuer organization |
| issued_date | DATE | Issue date |
| expiration_date | DATE | Expiration date |

### 5.9 Achievements Table
| Column | Type | Description |
|---|---|---|
| achievement_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| title | VARCHAR | Achievement title |
| description | TEXT | Achievement description |
| achieved_date | DATE | Achievement date |

### 5.10 ChatHistory Table
| Column | Type | Description |
|---|---|---|
| chat_id | UUID / INT | Primary key |
| student_id | UUID / INT | Foreign key to Student |
| conversation_id | VARCHAR | Conversation identifier |
| role | VARCHAR | user / assistant / system |
| message | TEXT | Chat content |
| created_at | TIMESTAMP | Message timestamp |

### 5.11 GeneratedFile Table
| Column | Type | Description |
|---|---|---|---|
| file_id | UUID / INT | Primary key |
| resume_id | UUID / INT | Foreign key to Resume |
| pdf_path | VARCHAR | File path for PDF |
| docx_path | VARCHAR | File path for DOCX |
| generated_at | TIMESTAMP | Generation timestamp |

### 5.12 VectorMetadata Table
| Column | Type | Description |
|---|---|---|
| vector_id | UUID / INT | Primary key |
| document_type | VARCHAR | resume / chat / pdf |
| document_reference | VARCHAR | Pointer to source item |
| embedding_id | VARCHAR | Embedding identifier |
| faiss_index | VARCHAR | Index namespace |
| created_at | TIMESTAMP | Metadata creation time |

## 6. Relationships
The relational model is built around the Resume entity.

```text
Student (1) -> Resume (Many)
Resume (1) -> Education (Many)
Resume (1) -> Skills (Many)
Resume (1) -> Projects (Many)
Resume (1) -> Experience (Many)
Resume (1) -> Certifications (Many)
Resume (1) -> Achievements (Many)
Student (1) -> ChatHistory (Many)
Resume (1) -> GeneratedFile (Many)
GeneratedFile (1) -> VectorMetadata (1)
```

## 7. Indexing Strategy
Recommended indexes:
- Primary keys on all tables
- Foreign keys on child tables
- Unique index on Student.email
- Index on ChatHistory.conversation_id
- Index on Resume.student_id
- Index on VectorMetadata.document_reference
- Vector index in FAISS for embeddings

## 8. Storage Architecture
The system separates transactional data from vector data.

```text
Relational DB
  ├── Student
  ├── Resume
  ├── ChatHistory
  ├── Metadata
  └── GeneratedFile

FAISS Vector Store
  ├── Resume Embeddings
  ├── Chat Embeddings
  └── File Embeddings
```

## 9. Data Flow Design
1. Student submits resume information.
2. Application stores structured data in the relational database.
3. The system generates embeddings for resume content and chat context.
4. Embeddings are stored in FAISS.
5. Generated PDF and DOCX files are stored and linked through metadata.

## 10. Design Notes
- Use UUIDs for globally unique identifiers in distributed deployments.
- Use encrypted password storage.
- Use timestamps for auditability.
- Maintain metadata links between generated files and vector records.
