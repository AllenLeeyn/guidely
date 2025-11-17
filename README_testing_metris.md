## Testing and Metris
### Prepared queries (Accuracy, Coverage, Latency)

**Question 1: What is Guidely**
**Answer:**
Guidely is a Retrieval-Augmented Generation (RAG) system designed to answer questions in plain language while citing its internal information sources. It features a React/Vite frontend, a FastAPI backend, and uses the Google genai API for embeddings and response generation. This tool is suitable for creating internal knowledge assistants that help users quickly and accurately find information from documents like policies, guides, and FAQs. [^1]

[Processed in 1.144 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5776
[^2]: README.md | Guidely > Features | Page 1 | distance=0.6045
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.6137

---

**Question 2: Question: What Is RAG?**
**Answer:**
Retrieval-Augmented Generation (RAG) is a technique that enhances large language models (LLMs) by combining information retrieval with text generation. Instead of answering queries based solely on pre-existing training data, a RAG system retrieves relevant documents from a specified set and then generates answers grounded in those documents. This allows LLMs to access domain-specific or recent information not included in their training data, reduce hallucinations, and include source citations for transparency and verification. RAG was first formally introduced in research in 2020 and has since become a standard approach for knowledge-grounded AI systems. [^2]

[Processed in 1.203 seconds]

Sources Used:

[^1]: README.md | Guidely > Features | Page 1 | distance=0.6926
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.6985
[^3]: README_Service.md | Service Layer | Page 1 | distance=0.7467

---

**Question 3: What Vector database and LLM does Guidely uses?**
**Answer:**
Guidely uses FAISS as its vector database and the Google GenAI API for its embeddings and LLM. [^1]

[Processed in 0.775 seconds]

Sources Used:

[^1]: README.md | Guidely > Technical Details | Page 1 | distance=0.4406
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.5094
[^3]: README_Model.md | Model Layer | Page 1 | distance=0.5324

---

**Question 4: Why was FAISS and GenAI chosen?**
**Answer:**
FAISS was chosen for its excellent performance in local environments, simple Python integration, and mature support for vector similarity search. GenAI was selected due to its generous free tier, predictable and cost-effective pricing, and a straightforward Python SDK integration. [^2]

[Processed in 1.334 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer > FAISS Service Overview | Page 1 | distance=0.5339
[^2]: README.md | Guidely > Technical Details | Page 1 | distance=0.6054
[^3]: README.md | Guidely > Overview | Page 1 | distance=0.6189

---

**Question 5: What is FAISS?**
**Answer:**
FAISS is a library for efficient similarity search and clustering of dense vectors [^1]. In the context of the system described, the FAISS Service is responsible for managing vector embeddings and enabling fast semantic retrieval of document chunks [^1]. It acts as the backbone of the RAG (Retrieval-Augmented Generation) pipeline, ensuring that the system can retrieve relevant context efficiently for question-answering [^1]. Its key responsibilities include embedding management, index management, chunk storage and retrieval, context preparation for the LLM, and answer generation [^1].

[Processed in 1.434 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer > FAISS Service Overview | Page 1 | distance=0.5319
[^2]: README_Service.md | Service Layer | Page 1 | distance=0.7048
[^3]: README_Model.md | Generate a secure 32-byte token | Page 1 | distance=0.7534

---

**Question 6: What are the features of guidely?**
**Answer:**
Guidely offers the following features:

User Interaction: Users can ask questions through a chat interface and receive concise answers with source references. They can also access their conversation history. [^1]
Admin Control: Administrators have full control over the document pipeline, including uploading documents in various formats (.txt, .md, .pdf, .docx, .html), reviewing and editing annotated text files, and updating or re-indexing files. [^1]
Document Support: Guidely supports uploading and indexing documents in .txt, .md, .pdf, .docx, and .html formats. [^1]
Knowledge Base Management: Admins are responsible for maintaining the knowledge base, while all users can leverage it to find information quickly and accurately. [^1]
Account Types: Guidely supports two account types: Admin and User, each with different permissions. [^1]
RAG System: It is a Retrieval-Augmented Generation (RAG) system designed to answer questions in plain language while citing internal sources. [^2]
Technology Stack: It features a React/Vite frontend, a FastAPI backend, and uses Google genai API for embeddings and response generation. It also utilizes FAISS for semantic search and SQLite for structured storage. [^2][^3]
[Processed in 1.905 seconds]

Sources Used:

[^1]: README.md | Guidely > Features | Page 1 | distance=0.5183
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.5795
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5983

---

**Question 7: How does guidely work**
**Answer:**
Guidely is a RAG system that answers questions in plain language and cites its internal sources. It uses a React/Vite frontend, a FastAPI backend, and the Google genai API for embeddings and response generation. The process involves an admin uploading documents, which are then converted to .txt files, chunked, embedded, and indexed in FAISS and SQLite. When a user asks a question, it's embedded, and the top-k relevant chunks are retrieved. These chunks, along with the question, are sent to the LLM to generate a response with references to the sources. [^1]

[Processed in 1.428 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5577
[^2]: README.md | Guidely > Features | Page 1 | distance=0.5606
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5745

---

**Question 8: Can you explain the process of chunking, embedding and Indexing?**
**Answer:**
The chunking process transforms annotated text files into embedding-ready chunks. The Chunking Service reads annotated text files, detects markers like [H1:], [H2:], and [PG:], and splits the text into chunks primarily based on word count (max_words, min_words) with optional overlap (overlap) to maintain continuity. Headers (H1, H2) enrich chunk metadata and can trigger chunk commits for better context segmentation. Page markers are tracked for metadata but do not split chunks. Each chunk stores metadata such as File ID, Page number, Header hierarchy, Chunk index, and size. The output is a list of ChunkBase objects, ready for FAISS indexing and embedding generation [^1].

Embedding and indexing are handled by the FAISS Service. This service manages vector embeddings and enables fast semantic retrieval of document chunks. It generates embeddings for chunks using Google GenAI (gemini-embedding-001) and normalizes these vectors for cosine similarity calculations. The service then maintains FAISS indexes for each document source, storing chunks and their embeddings. For user queries, it generates query embeddings and performs a top-k nearest neighbor search within the FAISS index to retrieve relevant chunks based on semantic similarity and a distance threshold [^3]. The FAISS Service also prepares this retrieved context, including source citations, for the LLM to generate grounded answers [^3].

[Processed in 2.568 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer > Chunking Service | Page 1 | distance=0.5868
[^2]: README_Service.md | Service Layer | Page 1 | distance=0.6076
[^3]: README_Service.md | Service Layer > FAISS Service Overview | Page 1 | distance=0.6236

---

**Question 9: What are the different Layers of logic?**
**Answer:**
The application has the following layers of logic:

- Service Layer: Orchestrates the core business logic, bridging raw document data, vector embeddings, and semantic retrieval for question-answering. It manages document processing, chunk preparation, and retrieval-augmented generation (RAG). [^1]
- Controller Layer: Handles HTTP request routing, request validation, authentication/authorization, and orchestration of services. It provides the API endpoints for the frontend or other consumers. [^2]
[Processed in 1.225 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer | Page 1 | distance=0.7583
[^2]: README_Controller.md | Controller Layer | Page 1 | distance=0.8038
[^3]: README_Service.md | Service Layer > Annotation Service | Page 1 | distance=0.8169

---

**Question 10: What is the tech stack and how is the project structured?**
**Answer:**
The tech stack for Guidely includes:

* Frontend: React/Vite
* Backend: FastAPI
* Vector Database: FAISS
* Embeddings & LLM: Google GenAI API
* Relational Database: SQLite

The project structure is organized into backend and frontend directories.

The backend directory contains:

* main.py: The FastAPI application entrypoint.
* requirements.txt: Python backend dependencies.
* guidely_api.db: The SQLite relational database.
* routes/: Contains FastAPI controllers for HTTP endpoints, including:
    * ask.py: For chat and RAG queries.
    * auth.py: For authentication.
    * files.py: For file ingestion and indexing.
    * profile.py: For user profile management.
* utils.py: Utility functions.
* models/: Defines database models for various entities like chunks, conversations, files, users, etc.
* services/: Contains the core logic for services such as annotation, chunking, and FAISS integration.
* uploaded_files/: Stores raw uploaded files.
* data/: Stores annotated text files.
The frontend directory contains:

* dist/: Production build, served by FastAPI.
* public/: Public assets.
* src/: Frontend source code, including:
    * pages/: Main screens like chat, file editing, login, profile, and signup.
    * services/api.js: API wrapper for the backend.
    * index.css: Global styles.
    * App.jsx: Application routing and layout.
Additionally, there is a Makefile for setup, run, and clean commands.

[Processed in 2.184 seconds]

Sources Used:

[^1]: README.md | Guidely > Technical Details | Page 1 | distance=0.5134
[^2]: README_Model.md | Model Layer | Page 1 | distance=0.6423
[^3]: README_Service.md | Service Layer | Page 1 | distance=0.6498

---

**Question 11: How do you setup and run guidely?**
**Answer:**
To set up and run Guidely, you can use the Makefile which simplifies installation, environment setup, development, and running the full-stack application. [^1]

Here are the relevant Makefile commands:

* make install: This command installs the backend Python dependencies and the frontend npm packages. [^1]
* make run: This command builds the frontend and starts the FastAPI with the bundled UI. [^1]
* make clean: This command removes the backend virtual environment and frontend node_modules. [^1]
* make help: This command displays all available commands. [^1]
Before using the Makefile, ensure you have the following prerequisites installed:

* Python 3.9+ [^1]
* npm / Node.js [^1]
* make (on Linux/macOS; optional on Windows, can be run via WSL, Git Bash, or the GNU Make port for Windows). [^1]

Additionally, to use Guidely, you will need a Google genai API key. This key is automatically picked up by genai.Client() from the environment variable GEMINI_API_KEY. Instructions for setting this variable are provided for macOS/Linux and Windows. [^1]

[Processed in 1.548 seconds]

Sources Used:

[^1]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.5134
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.5642
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5713

---

**Question 12: How can i set the api key for mac??**
**Answer:**
To set the API key for macOS, you can do it temporarily for the current terminal session by running:

export GEMINI_API_KEY="your_api_key_here"

For a permanent solution that applies to every terminal session, follow these steps:

1. Open ~/.bashrc or ~/.zshrc in a text editor.
2. Add the following line:
    export GEMINI_API_KEY="your_api_key_here"
3. Reload your shell configuration by running:
    source ~/.bashrc
    or
    source ~/.zshrc
[^2]

[Processed in 1.779 seconds]

Sources Used:

[^1]: README.md | Guidely > Limitations | Page 1 | distance=0.7365
[^2]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.7515

---

**Question 13: What are the limitations of Geuidely**
**Answer:**
Guidely has several limitations:

- Dataset Size: It is optimized for small to medium document sets (hundreds of files). Performance may decrease with very large datasets. The in-memory FAISS index limits dataset size to the available RAM. For larger datasets, persistent indexing and dynamic loading of index partitions are needed. [^1]
- Input Quality: Basic text extraction might not perfectly capture complex visual elements like tables or figures, or logical document structures like nested headings, potentially leading to suboptimal chunking. [^1]
- Media Support: It does not process non-textual content such as images, tables, or video files. [^1]
- Document Update Overhead: Deleting, re-chunking, and re-indexing documents for edits is computationally intensive and causes brief unavailability for that specific document. [^1]
- Cache Staleness Risk: The system uses simple question-hash matching for caching. When a document is re-indexed, old cached answers might become factually incorrect. The cache for re-indexed documents needs manual invalidation or flushing, as automatic version validation is not performed. [^1]
- Generative AI Dependencies: The system is limited by the Google GenAI API's capabilities, bandwidth, and latency. [^1]
- Cost/Quality Trade-off: Using Gemini 2.5 Flash-Lite prioritizes low cost and low latency but results in reduced peak performance for highly complex reasoning or multi-step synthesis tasks compared to larger models. [^1]
- Latent Reliability Issues: The system is subject to external API performance fluctuations. Flash-Lite, being highly compressed, may occasionally produce less reliable or truncated output under peak load or with high complexity. [^1]
- Heading and Information Extraction: Depending on document formatting, headings and other information may not be perfectly extracted during the conversion to raw text. [^2, ^3]
[Processed in 2.050 seconds]

Sources Used:

[^1]: README.md | Guidely > Limitations | Page 1 | distance=0.5397
[^2]: README.md | Guidely > Features | Page 1 | distance=0.6482
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.6601

---

**Question 14: What are the challenges?**
**Answer:**
The challenges include:

- Dataset Size: Performance may decrease with very large datasets, and the current in-memory FAISS index is limited by available RAM. Scaling for larger datasets requires persistent indexing and dynamic loading of index partitions. [^1]
- Input Quality: Basic text extraction might not perfectly capture complex visual elements or document structure, potentially leading to suboptimal chunking. [^1]
- Media Support: There is no processing for non-textual content like images, tables, or video files. [^1]
Document Update Overhead: Deleting, re-chunking, and re-indexing documents is computationally intensive and causes brief unavailability for that specific document. [^1]
- Cache Staleness Risk: The system relies on simple question-hash matching for caching. When a document is re-indexed, old cached answers might become incorrect. Manual cache invalidation or flushing is required as there's no automatic version validation for cached answers. [^1]
- API Performance and Cost: The system is limited by the Google GenAI API's capabilities, bandwidth, and latency. [^1]
- Cost/Quality Trade-off: Using Gemini 2.5 Flash-Lite for low-cost scaling and low latency means reduced peak performance on highly complex reasoning or multi-step synthesis tasks compared to larger models. [^1]
- Latent Reliability Issues: The system is subject to external API performance fluctuations. Flash-Lite, being highly compressed, may occasionally produce less reliable or truncated output under peak load or with high complexity. [^1]

[Processed in 2.583 seconds]

Sources Used:

[^1]: README.md | Guidely > Limitations | Page 1 | distance=0.7646
[^2]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.8037
[^3]: README.md | Guidely > Overview | Page 1 | distance=0.8141

---

**Question 15: how do you use guidely**
**Answer:**
To use Guidely, a user must first log in or sign up for an account. [^2]

Once logged in, users can:

Ask questions through the chat interface. [^2]
View answers generated by the RAG system. [^2]
See source references for each answer, including the file name, heading, or snippet. [^2]
Access conversation history to review past questions and answers. [^2]
Admins have additional features, including the ability to upload documents in various formats (.txt, .md, .pdf, .docx, .html), review and edit automatically generated annotated text files, update or re-index files, and trigger the indexing process. [^2]

[Processed in 1.081 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5732
[^2]: README.md | Guidely > Features | Page 1 | distance=0.5777
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5992

---

**Question 16: Can you descirbe the Model layer of Guidely**
**Answer:**
The Model layer in Guidely is managed by a single, lightweight class called DatabaseManager [^1]. This class handles the entire lifecycle of the SQLite database, including schema initialization and per-table model modules [^1].

Key features of the Model layer include:

- Single Shared DB Connection: DatabaseManager establishes one SQLite connection that is shared across all model modules, reducing overhead and ensuring transactional consistency [^1].
- Automatic Schema Initialization: On its first run, DatabaseManager checks for the existence of required tables and automatically initializes the database by reading the guidely_api.sql schema file if they are not found [^1].
- Modular Table Access: Each database table is encapsulated within a small, focused model class (e.g., UserDB, SessionDB, FileDB, ChunkDB, ConversationDB, QuestionDB) [^1]. This modular approach isolates table logic for easier testing, maintenance, and extension [^1].
- FastAPI Integration: The singleton DatabaseManager can be injected into FastAPI endpoints using the Depends() system, allowing all endpoints to share the same database connection [^1].
- Separation of Concerns: The Model layer is solely responsible for data persistence (storing, querying, and updating structured data) and does not handle search, embedding, or vector indexing [^1]. These operations are handled by the service layer [^1].
- Consistency & Deduplication: Tables include content_hash fields to prevent duplicate entries, and views simplify queries that join multiple tables [^1].
- Extensibility: Adding new tables or modules is straightforward by creating a new model class, adding it to DatabaseManager, and extending the schema file [^1].

The DatabaseManager is implemented using the Singleton design pattern to guarantee a single DB connection and shared state across modules, preventing issues like locks, inconsistent states, and excess memory usage [^3].

[Processed in 2.636 seconds]

Sources Used:

[^1]: README_Model.md | Model Layer | Page 1 | distance=0.4185
[^2]: README.md | Guidely > Technical Details | Page 1 | distance=0.5127
[^3]: README_Model.md | Generate a secure 32-byte token > DatabaseManager | Page 1 | distance=0.5272

---

**Question 17: Who created this Guidely?**
**Answer:**
Allen @AllenLeeyn

[Processed in 0.872 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5810
[^2]: README.md | Guidely > Technical Details | Page 1 | distance=0.6155
[^3]: README_Model.md | Model Layer | Page 1 | distance=0.6477

---

**Question 18: Who is AllenLeeyn?**
**Answer:**
AllenLeeyn is currently studying at grit:lab to become a full stack developer [^1]. He is developing his skills across the full stack, focusing on building intuitive user interfaces and designing the logic behind the scenes, striving to write clean, purposeful code [^1]. He is excited to keep learning, building, and collaborating on projects that help him grow and make a meaningful impact [^1].

He has worked on several projects, including:

A real-time multiplayer Bomberman experience [^2].
A ray tracing project that generates images by simulating light ray interactions with 3D objects [^2].
A Rust project simulating a smart intersection system for autonomous vehicles [^2].
A data analysis challenge for Ålands Idrott x Consilia, where he tackled the data reconciliation layer [^2].
A lightweight front-end for browsing Hacker News content, built to fetch live data from the Hacker News API [^2].
Allen Lee Yuan Neng also has experience as a 3D Digital City Modeler at AAM GEOSPATIAL PTE LTD, where he modeled, captured, and extracted features, visualized and classified point cloud data, and performed imagery editing [^3]. He also has experience as a freelance graphic designer and a training material engineer [^3]. He holds a Bachelor's Degree in Computer Science from the University of the People and a Diploma in Digital Entertainment Technology from Nanyang Polytechnic [^3].

[Processed in 2.419 seconds]

Sources Used:

[^1]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.6205
[^2]: Allen_Portfolio.html | About Allen > Projects | Page 1 | distance=0.6284
[^3]: LeeYuanNeng_Resume.pdf | EXPERIENCED IN FOLLOWING PROGRAMMING LANGUAGES | Page 1 | distance=0.6881

---

**Question 19: What are the project that Allen is involved?**
**Answer:**
Allen has been involved in several projects:

A fast-paced, browser-based multiplayer Bomberman experience. [^1]
A project that generates images by simulating how light rays interact with 3D objects using ray tracing. [^1]
A Rust project simulating a smart intersection system for autonomous vehicles. [^1]
A solution for the Ålands Idrott x Consilia Data Analysis Challenge, which involved a data reconciliation layer, UI, and charts for a lightweight local web app. [^1]
A lightweight, modern front-end for browsing Hacker News content, built to fetch live data from the Hacker News API. [^1]
[Processed in 1.559 seconds]

Sources Used:

[^1]: Allen_Portfolio.html | About Allen > Projects | Page 1 | distance=0.5645
[^2]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.5724
[^3]: LeeYuanNeng_Resume.pdf | EXPERIENCED IN FOLLOWING PROGRAMMING LANGUAGES | Page 1 | distance=0.7149

---

**Question 20: Can you tell me more about the ray tracing project?**
**Answer:**

The ray tracing project generates images by simulating how light rays interact with 3D objects before reaching the camera. It uses mathematical models to trace light as it bounces off or passes through objects, accumulating color along the way. This technique aims to mimic real-world light behavior and supports basic shapes like spheres, cubes, planes, and cylinders, with materials that control light interaction [^1].

[Processed in 1.257 seconds]

Sources Used:

[^1]: Allen_Portfolio.html | About Allen > Projects | Page 1 | distance=0.6438
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.8344
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.8492

---

