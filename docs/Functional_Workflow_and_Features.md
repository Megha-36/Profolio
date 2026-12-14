# Functional Workflow & Features Document

## 1. Introduction
This document outlines the workflows, actor interactions, and core features of the AI-powered Resume Builder application. It serves as a guide to understand how data moves through the system and how users interact with the platform.

## 2. Actors
- **Student**: The primary end-user who interacts with the system to build and export their resume.
- **Admin**: System operators who manage users, monitor usage, and have oversight of all records.
- **AI Chatbot**: The LLM-powered assistant (Llama 3.3 via OpenRouter) that guides the student and optimizes content.

---

## 3. Workflows

### 3.1 Student Workflow
1. **Registration/Login**: Student creates an account or logs in.
2. **Dashboard**: Student views past resumes or starts a new session.
3. **Start Resume Chat**: Initiates the AI builder.
4. **Interactive Q&A**: AI asks targeted questions; Student answers.
5. **Resume Generation**: System structures the collected data into a resume format.
6. **ATS Optimization**: AI refines the text to score high on ATS checks.
7. **Document Generation**: System generates PDF and DOCX files.
8. **Save & Store**: Resume data, chat history, and files are saved to the relational database.
9. **Vectorization**: Content is embedded and stored in FAISS for future RAG searches.
10. **Download**: Student downloads the finalized files.

### 3.2 Admin Workflow
1. **Admin Login**: Admin authenticates into a secure portal.
2. **Dashboard**: Views high-level metrics and system health.
3. **Data Management**: Can view Students, Resumes, Chat Histories.
4. **Vector DB Management**: Can inspect or delete FAISS embeddings.
5. **Moderation**: Can download PDFs or delete records as necessary.
6. **Analytics**: Views application usage statistics.

### 3.3 AI Chatbot Workflow
1. **Start Conversation**: Greets the user and explains the process.
2. **Data Collection**: Systematically asks for Personal Details, Education, Skills, Projects, Experience, and Certifications.
3. **Analysis**: Analyzes provided information for gaps or improvements.
4. **Recommendations**: Suggests missing skills or impactful project descriptions.
5. **Optimization**: Refines language for ATS compliance and professional tone.
6. **Finalization**: Triggers the system to compile the final resume object.

---

## 4. Feature List

### 4.1 Authentication
- Student Login/Registration
- Admin Login
- Password Encryption (Bcrypt)
- Session/JWT Management

### 4.2 Resume Builder
- Conversational AI Interface
- ATS-optimized text generation
- Real-time Resume Preview
- Manual Resume Editing
- Multi-version Support (Resume Versioning)

### 4.3 File Management
- High-fidelity PDF Generation
- Editable DOCX Generation
- Cloud/Local File Storage
- One-click Downloads

### 4.4 AI Features
- Automated Resume Improvement
- Grammar and Tone Correction
- ATS Score Estimation and Optimization
- Skill and Project Recommendations based on target role

### 4.5 Vector Database Features
- Store Chat, Resume, and PDF Embeddings
- Semantic Search capabilities
- RAG for Context Retrieval during chats
- Similar Resume Discovery
- Embedding Viewer for Admins
- Deletion/Pruning of old embeddings

### 4.6 Admin Features
- View All Users, Chats, PDFs, DOCX files
- View Vector Database mappings
- Record Deletion (GDPR/Compliance)
- System Analytics Dashboard

### 4.7 Student Features
- Profile Management
- Resume Creation and History
- Download Center
- Chat History Review

---

## 5. Complete System Workflow

```mermaid
flowchart TD
    Student((Student)) --> Auth[Authentication]
    Auth --> Dashboard[Student Dashboard]
    Dashboard --> Chatbot[AI Resume Chatbot]
    
    Chatbot --> GenResume[Resume Generation]
    Chatbot --> History[Chat History]
    
    GenResume --> ATS[ATS Optimization]
    History --> SaveMsg[Save Messages]
    
    ATS --> Embeddings[Generate Embeddings]
    SaveMsg --> Embeddings
    
    Embeddings --> FAISS[(Store in FAISS Index)]
    
    ATS --> PDF[Generate PDF]
    ATS --> DOCX[Generate DOCX]
    
    PDF --> Metadata[Save Metadata]
    DOCX --> Metadata
    
    Metadata --> Download[Download Files]
    
    Admin((Admin)) --> AdminDash[Admin Dashboard]
    AdminDash -. Monitors .-> Metadata
    AdminDash -. Monitors .-> FAISS
```
