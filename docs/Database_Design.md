# Database Design Document

## 1. Introduction
**Purpose of Database:** To persistently store structured relational data (users, resumes, chat logs) and unstructured vector data (embeddings) for an AI-powered resume builder platform.

**Database Type:**
- **Relational:** PostgreSQL / MySQL (for structured data and relational integrity).
- **Vector Database:** FAISS (for high-performance similarity search and RAG capabilities).

---

## 2. Tables

### 2.1 Student Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `student_id` | UUID | Primary Key |
| `full_name` | VARCHAR(255) | Student Name |
| `email` | VARCHAR(255) | Login Email (Unique) |
| `password` | VARCHAR(255) | Encrypted Password Hash |
| `created_at` | TIMESTAMP | Account Creation Date |

### 2.2 Resume Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `resume_id` | UUID | Primary Key |
| `student_id` | UUID | Foreign Key -> Student |
| `title` | VARCHAR(255) | Resume Title/Version |
| `summary` | TEXT | Professional Summary |
| `created_date` | TIMESTAMP | Date Created |
| `updated_date` | TIMESTAMP | Last Updated |
| `status` | VARCHAR(50) | Draft, Final, etc. |

### 2.3 Education Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `education_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `college_name` | VARCHAR(255) | Institution Name |
| `degree` | VARCHAR(100) | Degree Name |
| `cgpa` | DECIMAL(3,2) | Grade / CGPA |
| `year` | VARCHAR(50) | Graduation Year/Duration |

### 2.4 Skills Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `skill_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `skill_name` | VARCHAR(100) | Name of Skill |
| `skill_category` | VARCHAR(100) | e.g., Technical, Soft |

### 2.5 Projects Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `project_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `title` | VARCHAR(255) | Project Title |
| `description` | TEXT | Project Details |
| `technologies` | VARCHAR(255) | Tech Stack |
| `github` | VARCHAR(255) | Repository URL |
| `live_demo` | VARCHAR(255) | Live Site URL |

### 2.6 Experience Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `experience_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `company` | VARCHAR(255) | Company Name |
| `role` | VARCHAR(255) | Job Title |
| `description` | TEXT | Responsibilities |
| `start_date` | DATE | Start Date |
| `end_date` | DATE | End Date (nullable) |

### 2.7 Certifications Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `cert_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `name` | VARCHAR(255) | Certification Name |
| `issuer` | VARCHAR(255) | Issuing Organization |
| `issue_date` | DATE | Date Issued |

### 2.8 Achievements Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `achievement_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `title` | VARCHAR(255) | Achievement Title |
| `description` | TEXT | Achievement Details |

### 2.9 Chat History Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `chat_id` | UUID | Primary Key |
| `student_id` | UUID | Foreign Key -> Student |
| `role` | VARCHAR(50) | 'user', 'assistant', 'system' |
| `message` | TEXT | Message Content |
| `timestamp` | TIMESTAMP | Message Time |
| `conversation_id` | UUID | Grouping ID for sessions |

### 2.10 Generated Files Table
| Column | Type | Description |
| :--- | :--- | :--- |
| `file_id` | UUID | Primary Key |
| `resume_id` | UUID | Foreign Key -> Resume |
| `pdf_path` | VARCHAR(500) | Path/URL to PDF |
| `word_path` | VARCHAR(500) | Path/URL to DOCX |
| `generated_at` | TIMESTAMP | Generation Time |

### 2.11 Vector Database Metadata
| Column | Type | Description |
| :--- | :--- | :--- |
| `vector_id` | UUID | Primary Key |
| `document_type` | VARCHAR(50) | 'resume', 'chat', 'pdf' |
| `document_reference` | UUID | Foreign Key to Source |
| `embedding_id` | VARCHAR(255) | ID in FAISS |
| `faiss_index` | VARCHAR(100) | Target Index Name |
| `created_at` | TIMESTAMP | Embedding Creation Time |

---

## 3. Relationships
- **Student (1) → Resume (Many)**: A student can generate multiple tailored resumes.
- **Resume (1) → Projects/Skills/Experience (Many)**: A single resume is composed of multiple section items.
- **Resume (1) → Files (One/Many)**: A resume maps to its generated PDF/Word files.
- **Student (1) → Chat History (Many)**: All interactions are logged against the student.

---

## 4. Indexing Strategy
- **Primary Keys**: B-Tree indexes automatically created on all `_id` columns.
- **Foreign Keys**: B-Tree indexes on `student_id`, `resume_id`, and `conversation_id` to speed up joins and filtering.
- **Unique Keys**: Unique index on `Student.email`.
- **Full Text Search**: GIN indices (PostgreSQL) on `Resume.summary`, `Projects.description`, and `Chat_History.message` for lexical search.
- **Vector Index**: FAISS HNSW or IVF indices for rapid cosine similarity searches on embeddings.

---

## 5. Storage Architecture

```mermaid
graph TD
    subgraph Relational Database [PostgreSQL / MySQL]
        S[Student]
        R[Resume]
        C[Chat]
        M[Metadata]
        S --> R
        S --> C
        R --> M
        C --> M
    end
    
    subgraph Vector Database [FAISS Index]
        RE[Resume Embeddings]
        CE[Chat Embeddings]
        PE[PDF Embeddings]
    end
    
    M -. Maps to .-> RE
    M -. Maps to .-> CE
    M -. Maps to .-> PE
```
