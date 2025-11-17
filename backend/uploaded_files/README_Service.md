# Service Layer

The service layer orchestrates the core business logic of the system, bridging **raw document data**, **vector embeddings**, and **semantic retrieval** for question-answering. It manages **document processing, chunk preparation, and retrieval-augmented generation (RAG)**, providing a clean interface for higher-level application components such as APIs or user-facing services.

At a high level, the service layer consists of **three main logical components**, each with clearly defined responsibilities:

### 1. **Annotation Service**

* **Purpose:** Transform raw documents (TXT, HTML, PDF, DOCX) into a structured, annotated text format suitable for chunking.
* **Key Tasks:**

  * Detect structural elements such as headings (`[H1:]`, `[H2:]`) and pages (`[PG:]`).
  * Standardize annotations for consistency across documents.
  * Preserve page and header metadata without splitting content unnecessarily (page splitting is avoided for chunking simplicity).
* **Outcome:** An annotated text file that retains structural context, ready for chunking.

### 2. **Chunking Service**

* **Purpose:** Convert annotated text files into **embedding-friendly chunks** for semantic search.
* **Key Tasks:**

  * Split text into chunks of a configurable size (e.g., 500–1000 words) with optional overlap (e.g., 50 words).
  * Preserve **structural metadata** (headers, page numbers) for context.
  * Avoid splitting purely by page markers—chunks are based on word count and semantic continuity.
* **Outcome:** A list of `ChunkBase` objects containing text and metadata, ready for embedding and storage.

### 3. **FAISS Service**

* **Purpose:** Manage embeddings, vector storage, and semantic retrieval to support RAG workflows.
* **Key Tasks:**

  * Generate embeddings for chunks and queries using Google GenAI (`gemini-embedding-001`).
  * Store vectors in FAISS indexes for fast similarity search.
  * Perform **top-k semantic search** and retrieve relevant chunks with metadata.
  * Prepare structured context for the LLM, including citations and source information.
  * Generate **grounded answers** using Google Gemini API, strictly based on retrieved context.
* **Outcome:** A ranked, source-cited response to user queries, ensuring factual and contextually grounded answers.

### **Data Flow Summary**

```
Raw Files → Annotation Service → Chunking Service → Embedding → FAISS Index → Retrieval → LLM Answer
```

### **Key Principles**

* **Separation of Concerns:** Each service has a focused responsibility—annotation, chunking, or retrieval—ensuring modularity.
* **RAG-Ready:** The pipeline guarantees that retrieved content can be reliably used to generate source-cited, context-aware answers.
* **Performance-Oriented:** Optimized for fast semantic search with FAISS and normalized embeddings.
* **Context Preservation:** Structural metadata (headers, pages) is preserved without forcing artificial splits that reduce semantic coherence.

---

## **Annotation Service**

The **Annotation Layer** is the first step in processing raw documents. Its primary goal is to **standardize and enrich document content** to make it suitable for downstream chunking, embedding, and retrieval.

### **Core Responsibilities**

1. **File Type Handling**

   * Supports multiple document formats: `.txt`, `.md`, `.html`, `.pdf`, `.docx`.
   * Automatically routes each file to the appropriate annotation function.

2. **Structural Marking**

   * Adds **markers** to indicate logical structure:

     * `[FILE: filename]` – Denotes the start of a file.
     * `[PG: n]` – Marks the beginning of a page.
     * `[PG_END]` – Marks the end of a page.
     * `[H1: heading]`, `[H2: subheading]` – Marks hierarchical headings.
   * These markers help in chunking, preserving document context, and later referencing in search results or answers.

3. **Text Normalization**

   * Strips unnecessary whitespace, empty lines, or irrelevant formatting.
   * Converts headings and important sections into structured annotations.

4. **Output**

   * Produces a **single annotated text file** per source file.
   * Ensures uniform structure, independent of original file type.

### **Annotation Strategy**

The strategy focuses on **preserving document context while simplifying downstream processing**:

1. **Hierarchical Context Preservation**

   * Headings (`H1`, `H2`) are captured so each chunk retains its location and meaning within the document.
   * Example: `[H1: Chapter 1] > [H2: Introduction]` → later used to provide context in search results.

2. **Page Awareness**

   * Marking page boundaries `[PG: n]` helps maintain the original document layout and enables precise source citation.

3. **Flexible Extensibility**

   * Modular functions for each file type allow easy addition of new formats (e.g., `.pptx`, `.epub`) without affecting other processing logic.

4. **Simplifying Chunking**

   * By providing a clean, line-based annotated text, the **chunking layer can simply read lines, detect markers, and split text**, without worrying about file-specific parsing.

In short, the **Annotation Layer is the “preprocessing brain”** that converts heterogeneous documents into a **unified, structured, and context-aware format** that the downstream layers (chunking, embedding, retrieval) rely on.

---

## **Chunking Service**

The **Chunking Service** is responsible for transforming annotated text files into **embedding-ready chunks** for retrieval and RAG workflows. It bridges the **Annotation Layer** and the **Vector/FAISS Layer** by producing structured pieces of text enriched with metadata.

### **Core Responsibilities**

1. **Read Annotated Files**

   * Accepts annotated text files generated by the Annotation Service.
   * Processes lines containing special markers: `[H1:]`, `[H2:]`, `[PG:]`, `[PG_END]`, etc.

2. **Split Text into Chunks**

   * **Primary Strategy:** Split text based on **word count**, not pages.

     * `max_words` defines the maximum size of a chunk (e.g., 500–1000 words).
     * `min_words` ensures chunks are not too small. (currently not enforce)
     * `overlap` preserves continuity between adjacent chunks (e.g., 50 words overlap).
   * **Headers:** `H1` and `H2` markers are used to enrich chunk metadata and may trigger chunk commits to improve context segmentation.
   * **Pages:** Page markers are **tracked for metadata only** but **do not split chunks**, avoiding issues with inconsistent page breaks in PDFs, DOCX, or other formats.

3. **Maintain Context Metadata**

   * Each chunk stores:

     * **File ID**
     * **Page number** (from `[PG:]` markers)
     * **Header hierarchy** (from `[H1:]` and `[H2:]`)
     * **Chunk index** and **size** (word count)
   * Metadata is crucial for **source tracing** during retrieval and RAG answer generation.

4. **Output Chunks**

   * Produces a **list of `ChunkBase` objects**, ready for:

     * FAISS indexing
     * Embedding generation
     * Downstream RAG usage
   * Does **not write to the database**; separation of concerns is maintained.

---

## **FAISS Service Overview**

The **FAISS Service** is responsible for managing **vector embeddings** and enabling **fast semantic retrieval** of document chunks. It acts as the backbone of the RAG (Retrieval-Augmented Generation) pipeline, ensuring that the system can retrieve relevant context efficiently for question-answering.

### **Purpose**

* Store, manage, and search vector embeddings for document chunks.
* Retrieve relevant content efficiently in response to user queries.
* Provide structured, metadata-rich context for the LLM to generate accurate, source-cited answers.

### **Key Responsibilities**

1. **Embedding Management**

   * Generate embeddings for chunks using **Google GenAI (`gemini-embedding-001`)**.
   * Normalize vectors for cosine similarity calculations.
   * Generate query embeddings for semantic search.

2. **Index Management**

   * Maintain **FAISS indexes** for each document source.
   * Handle creation, loading, and saving of FAISS indexes on disk.
   * Support custom ID mapping (file_id + chunk_index → FAISS ID) for deterministic retrieval.
   * Enable deletion or replacement of an entire source’s vectors.

3. **Chunk Storage & Retrieval**

   * Add chunks and their embeddings to FAISS index.
   * Perform **top-k nearest neighbor search** using query embeddings.
   * Retrieve metadata and chunk text from the database.
   * Filter results using a **distance threshold** to ensure only semantically relevant content is returned.

4. **Context Preparation for LLM**

   * Format retrieved chunks into structured context with:

     * Source citation (file name, page number, header)
     * Numbered references for superscripts in answers
   * Prepare context in a way that the LLM can consume directly for grounded answers.

5. **Answer Generation**

   * Integrate with **Google Gemini API** to generate answers.
   * Ensure responses are **strictly grounded in retrieved context**.
   * Apply RAG-specific rules:

     * Only cite sources once with superscript notation.
     * Return "Not available in provided documents" if context is missing.

### **Data Flow Summary**

```
Chunks + Metadata → Embedding → FAISS Index (store)
User Query → Embedding → FAISS Search → Top-k Chunks → Context → LLM → Answer
```

### **Design Principles**

* **High Performance:** Uses FAISS for extremely fast nearest-neighbor search, even with millions of vectors.
* **Deterministic Mapping:** Each chunk has a unique global FAISS ID derived from file_id + chunk_index.
* **Source-Aware:** Maintains per-source indexes to simplify updates and deletions.
* **RAG-Optimized:** Output context is structured for reliable use in LLM prompts.
* **Safe & Robust:** Handles missing chunks, empty indexes, and failed API calls gracefully.

In short, the FAISS Service is the **semantic search engine** of the system—it turns chunks into vectors, retrieves the most relevant ones quickly, and supplies structured context for accurate, source-aware answers.
