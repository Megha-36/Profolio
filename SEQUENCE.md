# bnmprompt - Message Flow Sequence

## Chat Request Flow

```mermaid
sequenceDiagram
    participant User as User (Browser)
    participant UI as index.html (Flask template)
    participant Web as Flask app.py
    participant Chat as chat.py
    participant API as OpenRouter API

    User->>UI: Types message + clicks Send
    UI->>Web: POST /chat {message, history}
    activate Web
    Web->>Chat: ask(message, history=history)
    activate Chat
    Chat->>Chat: RAG: retrieve_context(message) -> top chunks from ChromaDB
    alt Index exists and retrieval succeeds
        Chat->>Chat: Build messages: system context + history + {role:"user", content:message}
    else No index / retrieval fails
        Chat->>Chat: Build messages: history + {role:"user", content:message}
    end
    Chat->>Chat: Build payload {model, messages}
    Chat->>API: POST /api/v1/chat/completions (Bearer API_KEY)
    activate API
    API-->>Chat: 200 JSON {choices:[{message:{content}}]}
    deactivate API
    Chat->>Chat: Extract reply from choices[0].message.content
    Chat-->>Web: reply, request_payload, response_data
    deactivate Chat
    Web-->>UI: 200 JSON {reply, request_json, response_json}
    deactivate Web
    UI->>User: Renders bot reply bubble
    UI->>UI: Shows Request Payload / Response Meta panels
```

## Error Flow (Missing API Key / Invalid Message)

```mermaid
sequenceDiagram
    participant User as User (Browser)
    participant UI as index.html
    participant Web as Flask app.py
    participant Chat as chat.py

    User->>UI: Types message + clicks Send
    UI->>Web: POST /chat {message, history}
    activate Web
    alt Message is empty
        Web-->>UI: 400 {error: "Message is required."}
    else API call fails (e.g. no OPENROUTER_API_KEY)
        Web->>Chat: ask(message, history=history)
        activate Chat
        Chat-->>Web: raise RuntimeError
        deactivate Chat
        Web-->>UI: 500 {error: str(exc)}
    end
    deactivate Web
    UI->>User: Renders error bubble
```

## Components

| File                  | Role                                                      |
| --------------------- | --------------------------------------------------------- |
| `app.py`              | Flask server, routes `/`, `/chat`, `/rag/*`                |
| `chat.py`             | Loads `.env`, builds payload, calls OpenRouter via urllib  |
| `rag.py`              | Indexes `documents/` into ChromaDB, retrieves top-k chunks |
| `templates/index.html`| Chat UI, sends messages, renders JSON payload panels       |
| `runchat.ps1` / `.sh` | Port cleanup, `.env` loading, starts `app.py`             |
| `.env`                | Holds `OPENROUTER_API_KEY`, optional `EMBEDDING_MODEL`     |
| `documents/`          | Knowledge files indexed by RAG                            |
| `rag_chroma/`         | ChromaDB vector store (generated, gitignored)             |
