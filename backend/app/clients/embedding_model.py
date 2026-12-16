from sentence_transformers import SentenceTransformer

from app.config import settings


class EmbeddingModel:

    def __init__(self):
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)

    def embed_documents(self, texts: list[str]):
        vectors = self.model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True
        )

        return vectors

    def embed_query(self, text: str):
        vector = self.model.encode(
            [text],
            normalize_embeddings=True
        )

        return vector[0]

        