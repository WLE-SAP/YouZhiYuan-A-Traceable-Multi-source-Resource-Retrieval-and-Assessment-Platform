from __future__ import annotations

from loguru import logger

from app.config import Settings
from app.processing.normalize import cosine_similarity, hash_embedding


_EMBEDDERS: dict[tuple[str, str, int], "Embedder"] = {}


class Embedder:
    """Optional sentence-transformers backend with a deterministic fallback."""

    def __init__(self, settings: Settings):
        self.backend = (settings.embedding_backend or "hash").lower()
        self.dim = settings.embedding_dim
        self.model_name = settings.embedding_model
        self._model = None
        if self.backend in {"sentence-transformers", "sentence_transformers", "bge"}:
            self._load_model()
        elif self.backend not in {"hash", "auto"}:
            logger.warning(f"未知 embedding_backend={self.backend}，回退到 hash")
            self.backend = "hash"
        if self.backend == "auto":
            self.backend = "hash"

    def _load_model(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._model = SentenceTransformer(self.model_name)
            self.dim = int(self._model.get_sentence_embedding_dimension())
            self.backend = "sentence-transformers"
            logger.info(f"已加载向量模型 {self.model_name}（{self.dim} 维）")
        except Exception as exc:  # missing package or model cache
            logger.warning(f"向量模型不可用，回退到 hash：{exc}")
            self.backend = "hash"
            self._model = None

    @property
    def active_backend(self) -> str:
        return self.backend

    def embed(self, text: str) -> list[float]:
        if self._model is not None:
            try:
                vector = self._model.encode(text, normalize_embeddings=True)
                return [float(value) for value in vector]
            except Exception as exc:
                logger.warning(f"向量编码失败，回退到 hash：{exc}")
        return hash_embedding(text, self.dim)

    def similarity(self, left: list[float] | None, right: list[float] | None) -> float:
        return cosine_similarity(left, right)


def get_embedder(settings: Settings) -> Embedder:
    key = (settings.embedding_backend, settings.embedding_model, settings.embedding_dim)
    if key not in _EMBEDDERS:
        _EMBEDDERS[key] = Embedder(settings)
    return _EMBEDDERS[key]

