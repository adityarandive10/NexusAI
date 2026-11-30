from app.modules.embeddings.factory import create_embedding_provider
from app.modules.embeddings.service import EmbeddingService


def create_embedding_service() -> EmbeddingService:
    provider = create_embedding_provider()
    return EmbeddingService(provider)
