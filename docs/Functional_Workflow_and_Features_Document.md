# Functional Workflow & Features Document

## 1. Introduction
This document describes the application behavior from a user and system perspective. It defines the core workflows for students, admins, and the AI chatbot. It also provides a structured feature inventory for implementation and testing.

## 2. Actors
- Student
- Admin
- AI Chatbot
- System Backend

## 3. Student Workflow

```text
Student Registration
        ↓
Student Login
        ↓
Student Dashboard
        ↓
Start Resume Chat
        ↓
AI asks questions
        ↓
Student answers
        ↓
Resume generated
        ↓
ATS optimization
        ↓
Generate PDF
        ↓
Generate DOCX
        ↓
Save resume data
        ↓
Store chat history
        ↓
Generate embeddings
        ↓
Store in FAISS
        ↓
Download files
```

### 3.1 Student Registration
A student creates an account with basic credentials and receives access to the dashboard.

### 3.2 Student Login
The student logs in securely and is redirected to the dashboard.

### 3.3 Resume Creation Flow
The student begins a conversational resume-building session. The chatbot asks questions about:
- personal details
- education
- skills
- projects
- experience
- certifications
- achievements

### 3.4 Resume Generation
The system transforms the collected details into a polished resume structure.

### 3.5 File Generation
The system generates:
- PDF resume
- DOCX resume

### 3.6 Resume History
The student can revisit previous versions and downloads.

## 4. Admin Workflow

```text
Admin Login
        ↓
Admin Dashboard
        ↓
View Students
        ↓
View Resumes
        ↓
View Chat History
        ↓
View Vector Database
        ↓
Delete Records
        ↓
Download PDFs
        ↓
Analytics
```

### 4.1 Admin Login
Admin users authenticate with elevated permissions.

### 4.2 Admin Dashboard
The dashboard presents:
- total students
- total resumes
- total chat sessions
- total generated files
- vector metadata count

### 4.3 Admin Management Features
Admins can:
- review student accounts
- review resumes
- inspect chat records
- review vector metadata
- delete records when needed
- download files
- monitor analytics

## 5. AI Chatbot Workflow

```text
Start conversation
        ↓
Ask personal details
        ↓
Ask education
        ↓
Ask skills
        ↓
Ask projects
        ↓
Ask experience
        ↓
Ask certifications
        ↓
Analyze resume content
        ↓
Suggest missing skills
        ↓
Suggest projects
        ↓
Improve ATS score
        ↓
Generate resume
        ↓
Store data
```

### 5.1 Conversation Goals
The chatbot should:
- gather structured resume data
- detect missing information
- improve clarity and professionalism
- suggest missing skills and projects
- optimize content for ATS compatibility

## 6. Feature List

### 6.1 Authentication
- Student login
- Admin login
- Password encryption
- Session management
- Role-based access control

### 6.2 Resume Builder
- Conversational AI input
- ATS resume generation
- Resume preview
- Resume editing
- Multiple resume versions

### 6.3 File Management
- PDF generation
- DOCX generation
- Resume download
- Storage and retrieval

### 6.4 AI Features
- Resume improvement
- Grammar correction
- ATS optimization
- Skill recommendations
- Project recommendations
- Context-aware suggestions

### 6.5 Vector Database Features
- Store chat embeddings
- Store resume embeddings
- Store PDF or document embeddings
- Semantic search
- Similar resume search
- Context retrieval for AI
- Embedding viewer
- Delete embeddings

### 6.6 Admin Features
- View all users
- View all chats
- View all PDFs
- View all DOCX files
- View vector database
- Delete records
- Analytics dashboard

### 6.7 Student Features
- Profile management
- Resume creation
- Resume history
- Download resume
- Chat history
- Resume versioning

## 7. Complete System Workflow

```text
                 Student
                    │
                    ▼
            Authentication
                    │
                    ▼
        Student Dashboard
                    │
                    ▼
       AI Resume Chatbot
          ┌──────────┬──────────┐
          ▼          ▼          ▼
   Resume Data   Chat History   Suggestions
          │          │          │
          └──────────┼──────────┘
                     ▼
             ATS Optimization
                     │
                     ▼
            Generate Files
                     │
                     ├────────────► PDF
                     │
                     └────────────► DOCX
                     │
                     ▼
            Save Metadata
                     │
                     ▼
             FAISS Embeddings
                     │
                     ▼
               Admin Review
```

## 8. Functional Requirements Summary
The system must allow:
- secure registration and login
- guided conversational resume creation
- professional output generation
- persistent storage of data and files
- AI-driven enhancement of resume quality
- admin oversight of content and records

## 9. Expected User Experience
A student should be able to move from account creation to completed resume output in a simple and guided flow. The system should feel responsive, intelligent, and reliable while maintaining secure storage and proper traceability of generated content.
