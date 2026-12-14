# ER Diagram Document

## 1. Purpose
This document defines the entities, attributes, and relationships that form the foundation of the Resume Builder system. It provides a clear blueprint for the database design and ensures consistency across application modules, APIs, and data storage.

## 2. Project Overview
The system manages:
- student accounts and profiles
- resume records and supporting details
- AI-generated chat interactions
- generated PDF and DOCX files
- vector embeddings and metadata for semantic search
- administrative operations for reviewing and managing content

## 3. Database Entities

### 3.1 Student
Represents a registered user who creates and manages resumes.

Attributes:
- student_id (PK)
- full_name
- email
- password_hash
- created_at
- updated_at

### 3.2 Admin
Represents a system administrator.

Attributes:
- admin_id (PK)
- username
- password_hash
- created_at

### 3.3 Resume
Represents one resume created by a student.

Attributes:
- resume_id (PK)
- student_id (FK)
- title
- summary
- ats_score
- status
- created_at
- updated_at

### 3.4 Education
Stores education history associated with a resume.

Attributes:
- education_id (PK)
- resume_id (FK)
- institution_name
- degree
- field_of_study
- start_date
- end_date
- cgpa

### 3.5 Skills
Stores technical and professional skills linked to a resume.

Attributes:
- skill_id (PK)
- resume_id (FK)
- skill_name
- skill_category

### 3.6 Projects
Stores projects linked to a resume.

Attributes:
- project_id (PK)
- resume_id (FK)
- title
- description
- technologies
- github_url
- live_demo_url

### 3.7 Experience
Stores professional work experience.

Attributes:
- experience_id (PK)
- resume_id (FK)
- company_name
- role
- start_date
- end_date
- description

### 3.8 Certifications
Stores professional certifications.

Attributes:
- certification_id (PK)
- resume_id (FK)
- title
- issuer
- issued_date
- expiration_date

### 3.9 Achievements
Stores notable achievements linked to a resume.

Attributes:
- achievement_id (PK)
- resume_id (FK)
- title
- description
- achieved_date

### 3.10 ChatHistory
Stores AI conversation messages and session data.

Attributes:
- chat_id (PK)
- student_id (FK)
- conversation_id
- role
- message
- created_at

### 3.11 GeneratedFile
Stores generated output files for a resume.

Attributes:
- file_id (PK)
- resume_id (FK)
- pdf_path
- docx_path
- generated_at

### 3.12 VectorMetadata
Stores metadata for embeddings stored in the vector database.

Attributes:
- vector_id (PK)
- document_type
- document_reference
- embedding_id
- faiss_index
- created_at

## 4. Relationships

### 4.1 Student to Resume
- One Student can create many Resumes.
- One Resume belongs to one Student.
- Cardinality: 1:N

### 4.2 Resume to Education
- One Resume can have many Education entries.
- Cardinality: 1:N

### 4.3 Resume to Skills
- One Resume can have many Skills.
- Cardinality: 1:N

### 4.4 Resume to Projects
- One Resume can have many Projects.
- Cardinality: 1:N

### 4.5 Resume to Experience
- One Resume can have many Experience entries.
- Cardinality: 1:N

### 4.6 Resume to Certifications
- One Resume can have many Certifications.
- Cardinality: 1:N

### 4.7 Resume to Achievements
- One Resume can have many Achievements.
- Cardinality: 1:N

### 4.8 Student to ChatHistory
- One Student can have many chat messages.
- Cardinality: 1:N

### 4.9 Resume to GeneratedFile
- One Resume can generate many files.
- Cardinality: 1:N

### 4.10 GeneratedFile to VectorMetadata
- One GeneratedFile can have one metadata record.
- Cardinality: 1:1

## 5. Cardinality Summary

Student
- 1 to many Resume
- 1 to many ChatHistory

Resume
- 1 to many Education
- 1 to many Skills
- 1 to many Projects
- 1 to many Experience
- 1 to many Certifications
- 1 to many Achievements
- 1 to many GeneratedFile

## 6. Primary Keys
- Student: student_id
- Admin: admin_id
- Resume: resume_id
- Education: education_id
- Skills: skill_id
- Projects: project_id
- Experience: experience_id
- Certifications: certification_id
- Achievements: achievement_id
- ChatHistory: chat_id
- GeneratedFile: file_id
- VectorMetadata: vector_id

## 7. Foreign Keys
- Resume.student_id -> Student.student_id
- Education.resume_id -> Resume.resume_id
- Skills.resume_id -> Resume.resume_id
- Projects.resume_id -> Resume.resume_id
- Experience.resume_id -> Resume.resume_id
- Certifications.resume_id -> Resume.resume_id
- Achievements.resume_id -> Resume.resume_id
- ChatHistory.student_id -> Student.student_id
- GeneratedFile.resume_id -> Resume.resume_id
- VectorMetadata.document_reference -> GeneratedFile.file_id or Resume.resume_id depending on implementation

## 8. Complete ER Diagram

```text
Student 1 --- N Resume 1 --- N Education
   |               |               |
   |               |               +--- Skills
   |               |               +--- Projects
   |               |               +--- Experience
   |               |               +--- Certifications
   |               |               +--- Achievements
   |               |               +--- GeneratedFile
   |               |
   |               +--- ChatHistory
   |
   +--- Admin

Resume 1 --- 1 GeneratedFile
GeneratedFile 1 --- 1 VectorMetadata
```

## 9. Relationship Explanation
The system is organized around a central Resume entity. A student owns one or more resumes. Each resume may contain many supporting components such as education, skills, projects, and work experience. Generated files and chat records are linked so the system can maintain complete traceability of resume creation history and AI interaction history.
