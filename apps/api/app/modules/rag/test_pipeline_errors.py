from app.modules.rag.pipeline_errors import (
    RAGMemoryError,
    RAGPipelineCitationError,
    RAGPipelineError,
    RAGPipelineGenerationError,
    RAGRetrievalError,
)


def test_pipeline_errors_share_common_base():
    errors = (
        RAGMemoryError("memory failed"),
        RAGRetrievalError("retrieval failed"),
        RAGPipelineGenerationError("generation failed"),
        RAGPipelineCitationError("citation failed"),
    )

    assert all(isinstance(error, RAGPipelineError) for error in errors)


def test_pipeline_error_preserves_message():
    error = RAGRetrievalError("Search unavailable")

    assert str(error) == "Search unavailable"
