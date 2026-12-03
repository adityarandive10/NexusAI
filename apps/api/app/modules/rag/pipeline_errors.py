class RAGPipelineError(Exception):
    """Base exception for RAG pipeline failures."""


class RAGRetrievalError(RAGPipelineError):
    """Raised when document retrieval fails."""


class RAGMemoryError(RAGPipelineError):
    """Raised when conversation history cannot be loaded."""


class RAGPipelineGenerationError(RAGPipelineError):
    """Raised when answer generation fails."""


class RAGPipelineCitationError(RAGPipelineError):
    """Raised when citation validation cannot be completed."""
