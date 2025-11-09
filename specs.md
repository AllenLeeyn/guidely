# Specification

## Stack
- Frontend: Q&A dashboard with `React`
  - Search page: 
    - Enter  question
    - view generated answer
    - see source snippets/ files used
  - Admin page:
    - Upload/ edit documents
    - Trigger re-indexing

- Backend: `FastAPI`
  - Endpoint to upload documents and create embeddings.
  - Endpoint to store/retrieve embeddings from the vector database.
  - Endpoint to process a question, run vector search, and return an answer with references.
  - Return clean JSON, handle errors (empty query, missing docs, model timeouts).
- AI layer: `OpenAI API`
- DB layer: `FAISS / Pinecone` + `Sqlite`

## Functionality
- ingest company doc and index them with vector embedings
- searches the most relevant chunks
- ask an LLM to draft a concise answer with references
- show rnaked results and source for each answer
- support adding, editing and re-indexing content

## Steps
- convert supported documents to raw text
- split long files into small chunks (500 - 1000 tokens)
- create embedding using OpenAI (or equivalent) and store in vectorDB (FAISS, Pinecone, Weaviate)
- For each use query:
  - Embed the question
  - retrieve top-k chunkc via vector similarity
  - provide those chunks + question to LLM
  - Return the generated answer and reference sources (file names + optional snippet)

## File Structure
```
guidely/
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/       # reusable UI components
│       ├── pages/            # page-level components
│       ├── services/         # API calls to FastAPI
│       └── App.jsx
│
├── backend/
│   ├── main.py
│   ├── routes/
│   │   ├── documents.py       # file upload / reindex routes
│   │   ├── search.py          # Q&A / search routes
│   │   └── auth.py            # login/logout routes
│   ├── core/                  # app-wide settings, dependencies
│   │   ├── config.py          # env vars, paths
│   │   └── security.py        # password hashing, session utils
│   │
│   ├── models/
│   │   ├── chunk.py
│   │   ├── conversation.py
│   │   ├── db.py
│   │   ├── file.py
│   │   ├── question.py
│   │   ├── session.py
│   │   ├── user.py
│   │   ├── guidely_api.sql    # SQLite schema
│   │   └── guidely_api.db     # SQLite DB
│   │
│   ├── services/              # non-DB services
│   │   └── embeddings.py       # vector DB + OpenAI calls
│   │
│   └── data/
│       └── sample-docs/
│           ├── policy.txt
│           ├── faq.txt
│           └── guide.txt
│
├── requirements.txt
├── README.md
└── .env
```