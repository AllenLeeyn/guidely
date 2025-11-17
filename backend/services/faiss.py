from pathlib import Path
from typing import List, Optional, Tuple, Dict

import os
import faiss
import numpy as np
from google import genai
from google.genai import types

from models.db import DatabaseManager
from models.chunk import ChunkBase

DATA_DIR = Path(__file__).parent.parent / "data"

class FaissManager:
    _instance: "FaissManager | None" = None
    DISTANCE_THRESHOLD = 1.0

    def __init__(
        self,
        db: DatabaseManager,
        embedding_dim: int = 1536
    ):
        """
        db: your DatabaseManager instance
        embedding_dim: dimension of embedding vectors from Google GenAI
        """
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Missing GEMINI_API_KEY environment variable!")
        
        self.db = db
        self.embedding_dim = embedding_dim
        self.indexes: Dict[str, faiss.Index] = {} 
        self.client = genai.Client(api_key=api_key)
        self.load_all_indexes()

    # ------------------------
    # Embedding
    # ------------------------
    def embed_text(
        self, 
        text: str, 
        is_query: bool = False
    ) -> np.ndarray:
        """Generate normalized embedding using Google GenAI.
        If is_query=True, use RETRIEVAL_QUERY; else use RETRIEVAL_DOCUMENT."""
        task_type = "RETRIEVAL_QUERY" if is_query else "RETRIEVAL_DOCUMENT"
        result = self.client.models.embed_content(
            model="gemini-embedding-001",
            contents=[text],
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=self.embedding_dim
            )
        )
        vector = np.array(result.embeddings[0].values, dtype=np.float32)
        vector /= np.linalg.norm(vector)
        return vector
    
    # ------------------------
    # Global ID mapping
    # ------------------------
    def global_id(self, file_id: int, chunk_index: int, multiplier: int = 1_000_000) -> int:
        """Generate deterministic FAISS ID."""
        return file_id * multiplier + chunk_index

    def decode_global_id(self, faiss_id: int, multiplier: int = 1_000_000) -> Tuple[int, int]:
        """Decode FAISS ID back to file_id and chunk_index."""
        return faiss_id // multiplier, faiss_id % multiplier
    
    # ------------------------
    # Index loading/saving
    # ------------------------
    def index_path(self, source_name: str) -> Path:
        return DATA_DIR / f"{source_name}_index.faiss"

    def load_index(self, source_name: str) -> faiss.Index:
        """Load FAISS index from disk or initialize a new one."""
        path = self.index_path(source_name)
        if path.exists():
            index = faiss.read_index(str(path))
        else:
            # Use IndexIDMap to allow specifying custom IDs
            index = faiss.IndexIDMap(faiss.IndexFlatL2(self.embedding_dim))
        self.indexes[source_name] = index
        print(f"Initialized new FAISS index for source: '{source_name}' (Vectors: {index.ntotal})")
        return index

    def load_all_indexes(self):
        """Load all *.faiss files into memory at startup."""
        DATA_DIR.mkdir(exist_ok=True, parents=True)
        for file in DATA_DIR.glob("*_index.faiss"):
            name = file.stem.replace("_index", "")
            self.load_index(name)

    def save_index(self, source_name: str):
        """Save FAISS index to disk."""
        if source_name in self.indexes:
            faiss.write_index(self.indexes[source_name], str(self.index_path(source_name)))

    def get_index(self, source_name: str) -> faiss.Index:
        """Lazy-load index into memory."""
        if source_name not in self.indexes:
            self.load_index(source_name)
        return self.indexes[source_name]
    
    # ------------------------
    # Adding chunks
    # ------------------------
    def add_chunks(self, source_name: str, chunks: List[ChunkBase]) -> None:
        """
        Take a list of ChunkBase, generate embeddings, add them to the FAISS index,
        and update the chunks table in the DB.
        """
        if not chunks:
            return

        index = self.get_index(source_name)
        embeddings = []
        ids = []

        for i, chunk in enumerate(chunks):
            vec = self.embed_text(chunk.text)
            embeddings.append(vec)
            chunk.chunk_index = i
            ids.append(self.global_id(chunk.file_id, i))

        embeddings_np = np.array(embeddings, dtype=np.float32)
        ids_np = np.array(ids, dtype=np.int64)

        index.add_with_ids(embeddings_np, ids_np)
        self.save_index(source_name)
        self.db.chunkDB.insert_chunks(chunks)

    # -------------------------------
    # Search
    # -------------------------------
    def search(
        self,
        query_text: str,
        k: int = 3,
        source_name: Optional[str] = None
    ) -> List[Tuple[float, ChunkBase]]:
        """
        Search for top-k nearest chunks.
        Returns a list of tuples: (distance, ChunkBase)
        """
        query_vec = self.embed_text(query_text, is_query=True).reshape(1, -1)
        results: List[Tuple[float, ChunkBase]] = []

        # Determine which indexes to search
        sources = [source_name] if source_name else list(self.indexes.keys())

        for src in sources:
            index = self.get_index(src)
            if index.ntotal == 0:
                continue

            # FAISS search
            D, I = index.search(query_vec, k)
            print(f"Raw FAISS Search Results (Distances): {D[0]}")
            print(f"Raw FAISS Search Results (IDs): {I[0]}")

            for dist, faiss_id in zip(D[0], I[0]):
                if faiss_id == -1:
                    continue
                file_id, chunk_index = self.decode_global_id(faiss_id)

                # Retrieve the chunk from DB
                chunk: Optional[ChunkBase] = self.db.chunkDB.select_chunk_by_file_and_index(
                    file_id=file_id, 
                    chunk_index=chunk_index
                )
                if chunk is None:
                    continue  # Safety check

                if dist <= self.DISTANCE_THRESHOLD:
                    results.append((float(dist), chunk))

        # Sort by ascending distance
        results.sort(key=lambda x: x[0])
        return results[:k]

    # -------------------------------
    # Delete source index
    # -------------------------------
    def remove_source_vectors(self, source_name: str) -> None:
        """
        Remove all vectors from the FAISS index for the given source.
        """
        if source_name in self.indexes:
            del self.indexes[source_name]

        path = self.index_path(source_name)
        if path.exists():
            path.unlink()

        # Recreate empty index
        self.indexes[source_name] = faiss.IndexIDMap(
            faiss.IndexFlatL2(self.embedding_dim)
        )
        self.save_index(source_name)

    # ------------------------
    # CLASSMETHOD SINGLETON
    # ------------------------
    @classmethod
    def get(cls):
        """
        FastAPI dependency method.
        Usage:
            faiss: FaissManager = Depends(FaissManager.get)
        """
        if cls._instance is None:
            from models.db import DatabaseManager
            import os

            db = DatabaseManager.get()

            cls._instance = cls(
                db=db,
                embedding_dim=1536,
            )
        return cls._instance

    # ------------------------
    # LLM Generation
    # ------------------------
    def format_context_for_llm(self, faiss_results: List[Tuple[float, ChunkBase]]) -> str:
        """
        Formats the retrieved chunks into a single, structured string for the LLM prompt.
        """
        context = ""
        for i, (distance, chunk) in enumerate(faiss_results):
            
            filename = self.db.fileDB.select_file_by_id(chunk.file_id).filename
            header_info = f"{chunk.header}" if chunk.header else "No Header"

            # Assumes ChunkBase object has 'text' and 'source_name' or similar attributes
            context += (
                f"--- SOURCE {i+1} ---\n"
                f"Filename: {filename}\n"
                f"Top-level Page: {chunk.page}  (chunk may include additional [Page X] markers)\n"
                f"Header Context: {header_info}\n"
                f"Distance: {distance:.4f}\n"
                f"-----------------------------\n"
            )
            context += chunk.text.strip() + "\n\n"
        return context

    def generate_answer(
        self, 
        question: str, 
        faiss_results: List[Tuple[float, ChunkBase]],
        history: Optional[List] = None
    ) -> str:
        """
        Calls the Gemini API to generate an answer grounded in the retrieved chunks.
        
        Args:
            question: The user's current question.
            faiss_results: List of (distance, ChunkBase) tuples from the search.
            history: Optional list of previous Question objects (or similar) for context.
        """
        
        # 1. Build context and history strings
        context_str = self.format_context_for_llm(faiss_results)
        
        history_str = ""
        """ 
        if history:
            # Assuming 'history' contains objects with 'question' and 'answer' attributes
            for q in history:
                history_str += f"USER: {q.question}\nASSISTANT: {q.answer}\n"
        """
        
        # 2. System Instruction (RAG Prompt Engineering)
        system_instruction = (
            "You are expert RAG assistant.\n"
            "Answer QUESTION strictly using only procided CONTEXT.\n"
            "CONTEXT SOURCE chunks include annotations tags like:\n"
            "    [Page X]\n"
            "    [Header: A > B]\n\n"
            "Rules:\n"
            "- Mark each factual statement with a superscript number like [^1], [^2], etc.\n"
            "- Reuse the same number if the statement references a chunk/source already cited.\n"
            "- At the end of the answer, list all sources in order of appearance:\n"
            "  [^1]: Source: [filename], [Page X], [Header: A > B]\n"
            "- Use the closest tag to the cited text; never invent pages or headers.\n"
            "- If CONTEXT lacks info, clearly say 'Not available in provided documents.'\n\n"
            "Formatting instructions:\n"
            "- Respond in Markdown.\n"
            "- Use **bold** or *italic* if needed, and lists, code blocks, or tables where appropriate.\n"
            "- Superscripts for citations must be rendered like [^1], [^2]."
        )

        # 3. Construct the Final Prompt
        prompt = (
            f"--- SYSTEM INSTRUCTION ---\n{system_instruction}\n\n"
            f"--- CONTEXT (Retrieved Documents) ---\n{context_str}\n\n"
            f"--- QUESTION ---\n{question}"
        )

        # 4. Call the Gemini API
        try:
            response = self.client.models.generate_content(
                model='gemini-2.5-flash-lite', # Recommended for low-latency RAG
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1, # Low temperature for factual, grounded answers
                )
            )
            return response.text
        
        except Exception as e:
            # Log the error for debugging purposes
            print(f"Gemini API Error in generate_answer: {e}")
            raise RuntimeError(f"Gemini API Error: {e}")