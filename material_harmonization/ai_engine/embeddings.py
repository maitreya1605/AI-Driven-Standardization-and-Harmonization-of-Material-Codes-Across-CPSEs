import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from django.conf import settings
from sklearn.feature_extraction.text import HashingVectorizer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Generates and persists dense vector embeddings using Sentence-BERT
    (sentence-transformers/all-MiniLM-L6-v2), with a deterministic
    offline fallback if model weights are not cached locally.
    """

    _sbert_model = None
    _sbert_load_attempted = False

    def __init__(self, index_dir: Optional[Path] = None):
        cfg = getattr(settings, 'AI_ENGINE_CONFIG', {})
        self.model_name = cfg.get('SBERT_MODEL_NAME', 'sentence-transformers/all-MiniLM-L6-v2')
        self.index_dir = Path(index_dir or cfg.get('VECTOR_INDEX_DIR', Path(settings.BASE_DIR) / 'vector_index'))
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.vectors_path = self.index_dir / 'embeddings.npy'
        self.ids_path = self.index_dir / 'material_ids.json'
        self._fallback_vectorizer = HashingVectorizer(
            n_features=384, ngram_range=(1, 2), norm='l2', alternate_sign=False
        )

    @classmethod
    def _get_sbert_model(cls, model_name: str):
        if cls._sbert_load_attempted:
            return cls._sbert_model
        cls._sbert_load_attempted = True
        try:
            from sentence_transformers import SentenceTransformer
            try:
                cls._sbert_model = SentenceTransformer(model_name, local_files_only=True)
            except Exception:
                import sys
                if 'test' in sys.argv:
                    cls._sbert_model = None
                else:
                    cls._sbert_model = SentenceTransformer(model_name)
        except Exception as exc:
            logger.warning(
                'SentenceTransformer (%s) unavailable (%s). Using deterministic 384-d HashingVectorizer fallback.',
                model_name,
                exc,
            )
            cls._sbert_model = None
        return cls._sbert_model

    def encode(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)

        model = self._get_sbert_model(self.model_name)
        if model is not None:
            vecs = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
            return np.asarray(vecs, dtype=np.float32)

        # Deterministic normalized 384-d fallback
        mat = self._fallback_vectorizer.transform(texts).toarray().astype(np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return mat / norms

    def save_index(self, material_ids: List[int], vectors: np.ndarray) -> None:
        np.save(self.vectors_path, vectors)
        with open(self.ids_path, 'w', encoding='utf-8') as f:
            json.dump(material_ids, f)

    def load_index(self) -> Tuple[List[int], np.ndarray]:
        if not self.vectors_path.exists() or not self.ids_path.exists():
            return [], np.zeros((0, 384), dtype=np.float32)
        with open(self.ids_path, 'r', encoding='utf-8') as f:
            material_ids = json.load(f)
        vectors = np.load(self.vectors_path)
        return material_ids, vectors

    def upsert_materials(self, id_to_text: Dict[int, str]) -> Tuple[List[int], np.ndarray]:
        """Encodes and persists embeddings for the given material ID -> text map."""
        existing_ids, existing_vecs = self.load_index()
        id_map: Dict[int, np.ndarray] = {}
        for idx, mid in enumerate(existing_ids):
            if idx < len(existing_vecs):
                id_map[int(mid)] = existing_vecs[idx]

        if id_to_text:
            new_ids = list(id_to_text.keys())
            new_texts = [id_to_text[mid] for mid in new_ids]
            new_vecs = self.encode(new_texts)
            for mid, vec in zip(new_ids, new_vecs):
                id_map[int(mid)] = vec

        sorted_ids = sorted(id_map.keys())
        if not sorted_ids:
            empty = np.zeros((0, 384), dtype=np.float32)
            self.save_index([], empty)
            return [], empty

        stacked = np.vstack([id_map[mid] for mid in sorted_ids]).astype(np.float32)
        self.save_index(sorted_ids, stacked)
        return sorted_ids, stacked
