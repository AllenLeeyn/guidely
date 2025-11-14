from pathlib import Path
from typing import List, Optional, Tuple, Dict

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
        embedding_dim: int = 1536,
        api_key: str | None = None
    ):
        """
        db: your DatabaseManager instance
        embedding_dim: dimension of embedding vectors from Google GenAI
        """
        if not api_key:
            raise ValueError("GENAI_API_KEY must be provided to FaissManager")
        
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
        k: int = 5,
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

            for dist, faiss_id in zip(D[0], I[0]):
                if faiss_id == -1:
                    continue

                # Retrieve the chunk from DB
                chunk: Optional[ChunkBase] = self.db.chunkDB.select_chunk_by_id(faiss_id)
                if chunk is None:
                    continue  # Safety check

                if dist <= self.DISTANCE_THRESHOLD:
                    results.append((float(dist), chunk))

        # Sort by ascending distance
        results.sort(key=lambda x: x[0])
        return results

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
            api_key = os.getenv("GENAI_API_KEY")

            cls._instance = cls(
                db=db,
                embedding_dim=1536,
                api_key=api_key
            )
        return cls._instance
