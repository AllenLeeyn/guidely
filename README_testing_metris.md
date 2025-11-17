## Testing and Metris
### Prepared queries (Accuracy, Coverage, Latency)

**Question 1: What is Guidely**
**Answer:**
Guidely is a Retrieval-Augmented Generation (RAG) system designed to answer questions in plain language while citing its internal sources of information [^1]. It features a React/Vite frontend, a FastAPI backend, and uses the Google genai API for embedding and response generation [^1]. This tool is ideal for creating internal knowledge assistants that help users quickly and accurately find information from documents like policies, guides, and FAQs [^1].

[Processed in 1.108 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5776
[^2]: README.md | Guidely > Features | Page 1 | distance=0.6045
[^3]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.6197

---

**Question 2: What Is RAG?**
**Answer:**
Retrieval-Augmented Generation (RAG) is a technique that enhances large language models (LLMs) by combining information retrieval with text generation [^2]. Instead of answering queries based solely on pre-existing training data, a RAG system retrieves relevant documents from a specified set and then generates answers grounded in those documents [^2]. This allows LLMs to access domain-specific or recent information not included in their training data, reduce hallucinations, and include source citations for transparency and verification [^2]. RAG was first formally introduced in research in 2020 and has since become a standard approach for knowledge-grounded AI systems [^2].

[Processed in 0.976 seconds]

Sources Used:

[^1]: README.md | Guidely > Features | Page 1 | distance=0.6926
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.6985
[^3]: README_Service.md | Service Layer | Page 1 | distance=0.7467

---

**Question 3: What Vector database and LLM does Guidely uses?**
**Answer:**
Guidely uses FAISS as its vector database and Google GenAI for its embeddings and LLM [^1].

[Processed in 1.016 seconds]

Sources Used:

[^1]: README.md | Guidely > Technical Details | Page 1 | distance=0.4403
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.5094
[^3]: README_Model.md | Model Layer | Page 1 | distance=0.5324

---

**Question 4: Why was FAISS and GenAI chosen?**
**Answer:**
FAISS was chosen for its excellent performance in local environments, simple Python integration, and mature support for vector similarity search [^2]. Google GenAI was chosen for the LLM component primarily due to its cost-effectiveness and ease of use for development, specifically citing a generous free tier, predictable pricing, and straightforward Python SDK integration [^2].

[Processed in 1.285 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer > FAISS Service Overview | Page 1 | distance=0.5339
[^2]: README.md | Guidely > Technical Details | Page 1 | distance=0.5900
[^3]: README.md | Guidely > Overview | Page 1 | distance=0.6189

---

**Question 5: What is FAISS?**
**Answer:**
FAISS is a library for efficient similarity search and clustering of dense vectors [^1]. It is used as a vector database within the FAISS Service to store and manage vector embeddings, enabling fast semantic retrieval of document chunks [^1]. The FAISS Service maintains FAISS indexes for each document source, handling their creation, loading, and saving on disk [^1]. It supports custom ID mapping for deterministic retrieval and allows for the deletion or replacement of an entire source's vectors [^1]. FAISS is chosen for its excellent performance in local environments, simple Python integration, and mature support for vector similarity search [^2].

[Processed in 1.322 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer > FAISS Service Overview | Page 1 | distance=0.5350
[^2]: README_Service.md | Service Layer | Page 1 | distance=0.7061
[^3]: README_Model.md | Generate a secure 32-byte token | Page 1 | distance=0.7585

---

**Question 6: What are the features of guidely?**
**Answer:**
Guidely offers the following features:

- Plain Language Answers with Source Citations: Users can ask questions and receive concise answers that include references to the source documents [^1].
- Admin Control over Document Management: Administrators can upload documents in various formats (.txt, .md, .pdf, .docx, .html), review and edit automatically generated annotated text files, and trigger indexing for semantic search [^1].
- User Access to Knowledge Base: All users, including administrators, can ask questions through a chat interface, view generated answers, and access conversation history [^1].
- Supported Document Types: Guidely supports .txt, .md, .pdf, .docx, and .html files for upload and indexing [^1].
- Semantic Search: It utilizes FAISS for semantic search capabilities [^2].
- Embeddings and LLM Generation: Employs Google GenAI API for embeddings and response generation [^2].
- Structured Storage: Uses SQLite for structured data storage [^2].
- Web UI and Backend: Features a React/Vite frontend and a FastAPI backend [^2].
[Processed in 2.070 seconds]

Sources Used:

[^1]: README.md | Guidely > Features | Page 1 | distance=0.5183
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.5795
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.6092

---

**Question 7: How does guidely work**
**Answer:**
Guidely operates as a Retrieval-Augmented Generation (RAG) system. The process begins when an administrator uploads documents, which are then converted to .txt format and annotated for chunking. These chunks are then embedded and indexed, with the data being stored in FAISS and SQLite. When a user asks a question, the question is embedded, and the top-k relevant chunks are retrieved. These retrieved chunks, along with the user's question, are sent to the LLM, which generates a response that includes references to the original sources [^1].

[Processed in 1.468 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5529
[^2]: README.md | Guidely > Features | Page 1 | distance=0.5562
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5778

---

**Question 8: Can you explain the process of chunking, embedding and Indexing?**
**Answer:**
The process of chunking, embedding, and indexing within Guidely involves several steps to prepare documents for semantic search and retrieval-augmented generation (RAG):

1. Annotation Service: This service transforms raw documents (like TXT, HTML, PDF, DOCX) into a structured, annotated text format. It identifies structural elements such as headings ([H1:], [H2:]) and page markers ([PG:]), standardizing these annotations for consistency. The outcome is an annotated text file that retains structural context, ready for the next stage [^2].

2. Chunking Service: This service takes the annotated text files and splits them into "embedding-ready chunks." The primary strategy for splitting is based on word count, with configurable max_words and min_words to define chunk size, and an overlap parameter to maintain continuity between chunks. Header markers (H1, H2) enrich chunk metadata and can influence chunk segmentation. Page markers are tracked for metadata but do not dictate chunk splits, ensuring semantic coherence. Each chunk stores metadata like File ID, page number, header hierarchy, chunk index, and size. The output is a list of ChunkBase objects, ready for embedding and storage [^1][^2].

3. FAISS Service (Embedding and Indexing): This service manages vector embeddings and enables fast semantic retrieval.

    - Embedding: It generates embeddings for the chunks using Google GenAI (gemini-embedding-001) and normalizes these vectors for cosine similarity calculations. It also generates query embeddings for semantic search [^3].
    - Indexing: The FAISS Service maintains FAISS indexes for each document source. It handles the creation, loading, and saving of these indexes on disk. It supports custom ID mapping for deterministic retrieval and allows for the deletion or replacement of an entire source's vectors. Chunks and their embeddings are added to the FAISS index, enabling fast nearest-neighbor search [^3].

This pipeline ensures that retrieved content can be reliably used to generate source-cited, context-aware answers [^2].

[Processed in 2.060 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer > Chunking Service | Page 1 | distance=0.5868
[^2]: README_Service.md | Service Layer | Page 1 | distance=0.6076
[^3]: README_Service.md | Service Layer > FAISS Service Overview | Page 1 | distance=0.6236

---

**Question 9: What are the different Layers of logic?**
**Answer:**
The application has three main logical layers:

1. Service Layer: This layer orchestrates the core business logic, connecting raw document data, vector embeddings, and semantic retrieval for question-answering. It handles document processing, chunk preparation, and Retrieval-Augmented Generation (RAG). It consists of three main components:

    - Annotation Service: Transforms raw documents into a structured, annotated text format by detecting structural elements like headings and pages, and standardizing annotations.
    - Chunking Service: Splits annotated text files into "embedding-friendly chunks" of a configurable size, preserving structural metadata.
    - FAISS Service: Manages embeddings, vector storage in FAISS indexes, and performs top-k semantic search to retrieve relevant chunks for RAG workflows. [^1]

2. Controller Layer: This layer handles HTTP request routing, validation, authentication/authorization, and orchestrates the services. It is implemented using FastAPI and provides API endpoints. It includes modules for:

    - Authentication (auth.py)
    - File Management (files.py)
    - Profile Management (profile.py)
    - Conversational/Query API (ask.py)
    - Utilities (utils.py) [^2]

3. Frontend Layer: While not explicitly detailed as a "layer of logic" in the provided text, the system features a React/Vite frontend that interacts with the backend API to provide a user interface for asking questions and managing documents. [^1]

[Processed in 1.712 seconds]

Sources Used:

[^1]: README_Service.md | Service Layer | Page 1 | distance=0.7583
[^2]: README_Controller.md | Controller Layer | Page 1 | distance=0.8038
[^3]: README_Service.md | Service Layer > Annotation Service | Page 1 | distance=0.8169

---

**Question 10: What is the tech stack and how is the project structured?**
**Answer:**
Guidely utilizes the following tech stack:

- Frontend: React/Vite [^1]
- Backend: FastAPI [^1]
- Vector Database: FAISS [^1]
- Embeddings & LLM: Google GenAI API [^1]
- Relational Database: SQLite [^1]

The project is structured into three main logical layers:

1. Frontend Layer: A React/Vite application that provides the user interface. [^1]
2. Controller Layer: Implemented using FastAPI, this layer handles HTTP request routing, validation, 3.authentication/authorization, and orchestrates the services. It includes modules for authentication, file management, profile management, and the conversational API. [^2]
3. Service Layer: This layer orchestrates the core business logic, including document processing, chunk preparation, and Retrieval-Augmented Generation (RAG). It comprises three main components:
    - Annotation Service: Transforms raw documents into a structured, annotated text format. [^3]
    - Chunking Service: Splits annotated text files into "embedding-friendly chunks." [^3]
    - FAISS Service: Manages embeddings, vector storage in FAISS indexes, and performs semantic search. [^3]

The Model Layer is also mentioned, which handles persistence using SQLite and is managed by a DatabaseManager class. [^2]

[Processed in 2.246 seconds]

Sources Used:

[^1]: README.md | Guidely > Technical Details | Page 1 | distance=0.5144
[^2]: README_Model.md | Model Layer | Page 1 | distance=0.6423
[^3]: README_Service.md | Service Layer | Page 1 | distance=0.6498

---

**Question 11: How do you setup and run guidely?**
**Answer:**
To set up and run Guidely, you will need Python 3.9+, npm/Node.js, and make (optional on Windows). The project includes a Makefile to simplify these processes.

Here are the key Makefile commands:

- make install: This command installs the necessary backend Python dependencies and frontend npm packages.
- make run: This command builds the frontend and then starts the FastAPI backend with the bundled UI.
- make clean: This command removes the backend virtual environment and the frontend node_modules.
- make help: This command displays all available commands in the Makefile.

Additionally, you will need a Google GenAI API key, which should be set as the environment variable GEMINI_API_KEY. Instructions for setting this variable temporarily or permanently are provided for macOS/Linux and Windows.

Once the application is running, you can access it via http://127.0.0.1:8000 (or the host/port specified by uvicorn), where you will be presented with a login page and a link to sign up [^1].

[Processed in 1.609 seconds]

Sources Used:

[^1]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.4689
[^2]: README.md | Guidely > Overview | Page 1 | distance=0.5642
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5807

---

**Question 12: How can i set the api key for mac??**
**Answer:**
To set the Google GenAI API key on macOS, you can do it temporarily for the current terminal session by using the following command:

`export GEMINI_API_KEY="your_api_key_here"`

If you want to set it permanently so that it applies to every terminal session, you need to add this line to your ~/.bashrc or ~/.zshrc file and then reload the file using source ~/.bashrc or source ~/.zshrc [^1].

[Processed in 1.238 seconds]

Sources Used:

[^1]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.7655

---

**Question 13: What are the limitations of Geuidely**
**Answer:**
Guidely has several limitations:

- Dataset Size: It is optimized for small to medium document sets and may experience performance degradation with very large datasets. [^1]
- Memory Dependency: The in-memory FAISS index limits the dataset size to the available RAM. Scaling for larger datasets would require persistent indexing and disk-based ANN structures. [^1]
Input Quality: Basic text extraction might not perfectly capture complex visual elements or logical document structures, potentially leading to suboptimal chunking. [^1]
- Media Support: It does not process non-textual content like images, tables, or video files. [^1]
Document Update Overhead: Re-indexing documents after edits is computationally intensive and can cause brief unavailability for that specific document. [^1]
- Cache Staleness Risk: The system relies on simple question-hash matching for caching. Old cached answers might become stale if the source data changes, requiring manual cache invalidation. [^1]
- Generative AI Dependencies: The system's performance is limited by the Google GenAI API's capabilities, bandwidth, and latency. [^1]
- Cost/Quality Trade-off: The use of Gemini 2.5 Flash-Lite prioritizes low cost and latency but may have reduced performance on highly complex reasoning tasks compared to larger models. [^1]
- Latent Reliability Issues: The system is subject to external API performance fluctuations, and Flash-Lite might occasionally produce less reliable or truncated output under peak load or high complexity. [^1]
[Processed in 2.015 seconds]

Sources Used:

[^1]: README.md | Guidely > Limitations | Page 1 | distance=0.4914
[^2]: README.md | Guidely > Features | Page 1 | distance=0.6482
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.6610

---

**Question 14: What are the challenges?**
**Answer:**
Guidely faces several challenges:

- Dataset Size: It is optimized for small to medium document sets and may experience performance degradation with very large datasets [^1].
- Memory Dependency: The in-memory FAISS index limits the dataset size to the available RAM. Scaling for larger datasets requires persistent indexing and disk-based ANN structures [^1].
- Input Quality: Basic text extraction might not perfectly capture complex visual elements or logical document structures, potentially leading to suboptimal chunking [^1].
- Media Support: It does not process non-textual content like images, tables, or video files [^1].
- Document Update Overhead: Re-indexing documents after edits is computationally intensive and can cause brief unavailability for that specific document [^1].
- Cache Staleness Risk: The system relies on simple question-hash matching for caching. Old cached answers might become stale if the source data changes, requiring manual cache invalidation [^1].
- Generative AI Dependencies: The system's performance is limited by the Google GenAI API's capabilities, bandwidth, and latency [^1].
- Cost/Quality Trade-off: The use of Gemini 2.5 Flash-Lite prioritizes low cost and latency but may have reduced performance on highly complex reasoning tasks compared to larger models [^1].
- Latent Reliability Issues: The system is subject to external API performance fluctuations, and Flash-Lite might occasionally produce less reliable or truncated output under peak load or high complexity [^1].
[Processed in 1.614 seconds]

Sources Used:

[^1]: README.md | Guidely > Limitations | Page 1 | distance=0.7662
[^2]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.8037
[^3]: README.md | Guidely > Overview | Page 1 | distance=0.8141

---

**Question 15: how do you use guidely**
**Answer:**
To use Guidely, you first need to set up and run the application. This involves installing Python 3.9+, npm/Node.js, and optionally make. You'll also need a Google GenAI API key, which should be set as the environment variable GEMINI_API_KEY.

Once the application is running, you can access it via http://127.0.0.1:8000. You will be presented with a login page, and if you don't have an account, there's a link to sign up.

Guidely supports two account types: Admin and User.

- Admins can upload documents in various formats (.txt, .md, .pdf, .docx, .html), review and edit annotated text files, and trigger indexing for semantic search.
- All users, including Admins, can ask questions through the chat interface, view the generated answers, see source references for each answer, and access their conversation history.
[Processed in 1.828 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5732
[^2]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.5749
[^3]: README.md | Guidely > Features | Page 1 | distance=0.5777

---

**Question 16: Can you descirbe the Model layer of Guidely**
**Answer:**
The Model layer of Guidely is responsible for handling data persistence using SQLite [^1]. It is managed by a single, lightweight class called DatabaseManager [^1]. This class orchestrates the entire lifecycle of the SQLite database, including schema initialization and managing per-table model modules [^1].

Key features of the Model layer include:

- Single Shared DB Connection: The DatabaseManager creates and shares one SQLite connection across all model modules, reducing overhead and ensuring transactional consistency [^1].
- Automatic Schema Initialization: On its first run, the DatabaseManager checks for the existence of required tables and automatically initializes the database from the guidely_api.sql schema file if they are not found [^1].
- Modular Table Access: Each database table is encapsulated within a small, focused model class. These classes handle CRUD operations for specific data, such as user accounts (UserDB), login sessions (SessionDB), uploaded file metadata (FileDB), file chunks (ChunkDB), chat threads (ConversationDB), user questions and LLM answers (QuestionDB), and the links between questions and their source chunks (QuestionChunkDB) [^1].
- FastAPI Integration: The singleton DatabaseManager can be injected into FastAPI endpoints using the Depends() system, allowing all endpoints to share the same database connection [^1].
Separation of Concerns: This layer solely handles persistence (storing, querying, and updating structured data). It does not manage search, embedding, or vector indexing, which are handled by the service layer [^1].
- Consistency & Deduplication: Tables include content_hash fields to prevent duplicate entries, and views simplify complex joins [^1].
- Extensibility: Adding new tables or modules is straightforward by creating a new model class and updating the schema file [^1].

The DatabaseManager is implemented as a singleton to guarantee a single DB connection across the application, preventing issues like locks, inconsistent state, and excess memory usage that can arise from multiple concurrent connections [^2].

[Processed in 2.422 seconds]

Sources Used:

[^1]: README_Model.md | Model Layer | Page 1 | distance=0.4364
[^2]: README_Model.md | Generate a secure 32-byte token > DatabaseManager | Page 1 | distance=0.5396
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.5481

---

**Question 17: Who created this Guidely?**
**Answer:**
Allen @AllenLeeyn created Guidely [^1].

[Processed in 0.914 seconds]

Sources Used:

[^1]: README.md | Guidely > Overview | Page 1 | distance=0.5810
[^2]: README.md | Guidely > Setup and Installation | Page 1 | distance=0.6199
[^3]: README.md | Guidely > Technical Details | Page 1 | distance=0.6247

---

**Question 18: What are the project that Allen is involved?**
**Answer:**
Allen has been involved in the following projects:

- Bomberman Experience: A real-time multiplayer Bomberman game developed for the browser, focusing on synchronization, concurrency, and 60 FPS performance [^1].
- Ray Tracing Project: A Rust project that simulates how light rays interact with 3D objects to generate images, supporting basic shapes and materials [^1].
- Smart Intersection System: A Rust simulation of a smart intersection designed to manage the flow of autonomous vehicles using a Crossing Manager to assign time slots and prevent collisions [^1].
- Ålands Idrott x Consilia Data Analysis Challenge: A hackathon project where Allen worked on the data reconciliation layer of a lightweight local web app [^1].
- ClonerNews: A lightweight front-end for browsing Hacker News content, built in 2 days to fetch live data from the Hacker News API and display it in a clean interface [^1].
[Processed in 1.419 seconds]

Sources Used:

[^1]: Allen_Portfolio.html | About Allen > Projects | Page 1 | distance=0.5742
[^2]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.5913
[^3]: LeeYuanNeng_Resume.pdf | EXPERIENCED IN FOLLOWING PROGRAMMING LANGUAGES | Page 1 | distance=0.7236

---

**Question 19: What is his allen's exprience**
**Answer:**
Allen's experience includes:

Full Stack Development: Currently studying at grit:lab to become a full stack developer, focusing on problem-solving, exploring new ideas and technologies, and writing clean, purposeful code [^1].
3D Digital City Modeler: Modeled, captured, and extracted features for 3D digital models of Singapore, including modeling buildings using Nverse, QC'ing point cloud data, and capturing city furniture using MicroStation and TopoDOT [^2]. Also involved in classification and QC of point cloud data using Elastic AAM and imagery editing using Photoshop [^2]. Assisted in setting workflows and task management, and modeled HDB blocks based on architecture plans [^2].
Freelance Graphic Designer: Created graphical elements for clients, mainly advertisements for F&B companies [^2].
Training Material Engineer: Created interactive training material using Flash with CG images and photos [^2].
Personal Assistant: Assisted a Managing Director and department heads with various duties [^2].
Bomberman Experience: Developed a real-time multiplayer browser-based Bomberman game, focusing on synchronization, concurrency, and 60 FPS performance [^3].
Ray Tracing Project: Developed a Rust project that simulates light ray interactions with 3D objects to generate images, supporting basic shapes and materials [^3].
Smart Intersection System: Simulated a smart intersection in Rust to manage autonomous vehicle flow using a Crossing Manager for time slot assignment and collision prevention [^3].
Ålands Idrott x Consilia Data Analysis Challenge: Worked on the data reconciliation layer of a lightweight local web app during a hackathon [^3].
ClonerNews: Built a lightweight front-end for browsing Hacker News content, fetching live data from the Hacker News API [^3].
[Processed in 2.615 seconds]

Sources Used:

[^1]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.5701
[^2]: LeeYuanNeng_Resume.pdf | EXPERIENCED IN FOLLOWING PROGRAMMING LANGUAGES | Page 1 | distance=0.6806
[^3]: Allen_Portfolio.html | About Allen > Projects | Page 1 | distance=0.6955

---

**Question 20: Is Lee yuan neng and Allen the same person??**
**Answer:**

Yes, Lee Yuan Neng and Allen are the same person [^1].

[Processed in 1.091 seconds]

Sources Used:

[^1]: LeeYuanNeng_Resume.pdf | EXPERIENCED IN FOLLOWING PROGRAMMING LANGUAGES | Page 1 | distance=0.6901
[^2]: Allen_Portfolio.html | About Allen | Page 1 | distance=0.6945
[^3]: Allen_Portfolio.html | About Allen > Projects | Page 1 | distance=0.7611

---

| **Metric**                        | **Description**                                                                | **Target/Threshold**                        | **Current Measurement** | **Comments/Notes**                                           |
| --------------------------------- | ------------------------------------------------------------------------------ | ------------------------------------------- | ----------------------- |
| **Retrieval@k (Top-3 relevance)** | Percentage of times relevant documents appear in the top 3 retrieved results   | > 80% (ideally > 90%)                       | 95.45%                  | 
| **Answer Reference Coverage**     | Percentage of answers with at least one correct source citation                | 100% (all answers should cite at least one) | TBD                     | 
| **Latency (Response Time)**       | Average response time (for cached embeddings)                                  | < 3 seconds                                 | 1.61 secs               |
| **Embedding Cache Effectiveness** | Rate at which unchanged files avoid re-embedding                               | 100% (no unnecessary re-embedding)          | 100%                    |