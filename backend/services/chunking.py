from pathlib import Path
from typing import List, Optional
from models.chunk import ChunkBase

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
        raise FileNotFoundError(f"Annotated file not found: {annotated_path}")

    lines = annotated_path.read_text(encoding="utf-8").splitlines()
    chunks: List[ChunkBase] = []
    current_words = []
    current_headers = []
    page: Optional[int] = None
    chunk_index = 1

    def commit_chunk():
        nonlocal chunk_index, current_words
        if not current_words:
            return
        text = " ".join(current_words).strip()
        if not text:
            return
        chunks.append(
            ChunkBase(
                file_id=file_id,
                chunk_index=chunk_index,
                text=text,
                size=len(text.split()),
                page=page,
                header=" > ".join(current_headers) if current_headers else None,
            )
        )
        chunk_index += 1
        if overlap > 0 and len(current_words) > overlap:
            current_words = current_words[-overlap:]
        else:
            current_words = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Handle markers
        if line.startswith("[PG:"):
            page = int(line.strip("[]").split(":")[1])
            continue
        elif line.startswith("[H1:"):
            current_headers = [line.strip("[]")[4:].strip()]
            continue
        elif line.startswith("[H2:"):
            commit_chunk()
            sub = line.strip("[]")[4:].strip()
            if not current_headers:
                current_headers = [sub]
            elif len(current_headers) == 1:
                current_headers.append(sub)
            else:
                current_headers[-1] = sub
            current_words.extend(sub.split())
            continue
        elif line.startswith("[FILE:") or line.startswith("[PG_END]"):
            continue

        # Add words
        words = line.split()
        current_words.extend(words)

        if len(current_words) >= max_words:
            commit_chunk()

    commit_chunk()
    return chunks
