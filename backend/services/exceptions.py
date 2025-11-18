
class RetrievalAugmentationError(Exception):
    """Base exception for all annotation-related application errors."""
    pass

class FileAccessError(RetrievalAugmentationError):
    """Raised when a file cannot be found or read (e.g., due to permissions)."""
    pass

class UnsupportedFileError(RetrievalAugmentationError):
    """Raised when the file type is not supported by the application."""
    pass

class ParsingError(RetrievalAugmentationError):
    """Raised when the content of a file is corrupted or cannot be processed by a library (e.g., PDF corruption)."""
    pass

class RetrievalAugmentationError(Exception):
    """Base exception for all errors within the Retrieval-Augmented Generation (RAG) pipeline."""
    pass

class EmbeddingError(RetrievalAugmentationError):
    """Raised when the document embedding process fails (e.g., API issues)."""
    pass

class IndexOperationError(RetrievalAugmentationError):
    """
    Raised specifically for failures during FAISS index operations, 
    such as loading a non-existent file or corrupted index state.
    """
    pass

class LlmGenerationError(RetrievalAugmentationError):
    """Raised when the final LLM generation call fails."""
    pass