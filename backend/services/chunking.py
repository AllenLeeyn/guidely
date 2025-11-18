from pathlib import Path
from typing import List, Optional
from models.chunk import ChunkBase
from services.exceptions import FileAccessError, ParsingError

def chunk_annotated_text_file(
    file_id: int,
    annotated_path: Path,
    min_words: int = 500,
    max_words: int = 1000,
    overlap: int = 50
) -> List[ChunkBase]:
    """
    Read an annotated text file and split it into embedding-friendly chunks.
    Returns a list of ChunkBase objects (no DB writes).
    """
    if not annotated_path.exists():
        raise FileAccessError(f"Annotated file not found: {annotated_path}")

    try:
        lines = annotated_path.read_text(encoding="utf-8").splitlines()
    except Exception as e:
        raise FileAccessError(f"Failed to read file content due to access or encoding issue: {e}") from e

    chunks: List[ChunkBase] = []
    current_words: List[str] = []
    current_headers: List[str] = [] 
    page: Optional[int] = None
    chunk_index = 0

    def commit_chunk():
        nonlocal chunk_index, current_words

        if not current_words or len(current_words) <= overlap:
            return
        
        text = " ".join(current_words).strip()
        if not text:
            return
        
        header_str = " > ".join(current_headers) if current_headers else None

        prefix = ""
        if page:
            prefix += f"[Page {page}]"
        if header_str:
            prefix += f" [Header: {header_str}]"

        full_text = f"{prefix}\n{text}"

        chunks.append(
            ChunkBase(
                file_id=file_id,
                chunk_index=chunk_index,
                text=full_text,
                size=len(text.split()),
                page=page,
                header=header_str,
            )
        )
        chunk_index += 1
        if overlap > 0 and len(current_words) > overlap:
            current_words = current_words[-overlap:]
        else:
            current_words = []

    try:
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Handle markers
            if line.startswith("[FILE:"):
                continue

            if line.startswith("[PG:"):
                page = int(line[4:-1])  # extract number
                continue

            if line.startswith("[PG_END]"):
                continue

            if line.startswith("[H1:"):
                commit_chunk()
                h1 = line[4:-1].strip()
                current_headers = [h1]
                continue

            if line.startswith("[H2:"):
                commit_chunk()
                h2 = line[4:-1].strip()

                if current_headers:
                    current_headers = [current_headers[0], h2]  # Keep H1, update H2
                else:
                    current_headers = [h2]  # Rare case: missing H1
                continue

            # Add words
            words = line.split()
            current_words.extend(words)

            if len(current_words) >= max_words:
                commit_chunk()
    except ParsingError:
        raise
    except Exception as e:
        raise ParsingError(f"Unexpected processing error during chunking: {e}") from e
    

    commit_chunk()
    return chunks
