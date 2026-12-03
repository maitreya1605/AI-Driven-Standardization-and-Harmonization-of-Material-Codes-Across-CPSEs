from typing import Any, Dict, List
import numpy as np
from django.conf import settings

from .embeddings import EmbeddingService
from .preprocessing import preprocess_description
from .similarity import (
    category_similarity,
    compute_weighted_score,
    exact_normalized_match,
    semantic_similarity,
    specification_similarity,
)
from .specification_extractor import extract_specifications


class MatchingPipeline:
    """
    End-to-end AI pipeline:
    1. Preprocess & extract technical specifications
    2. Generate & persist embeddings
    3. Compute pairwise semantic, specification, and category similarities
    4. Classify confidence tier (HIGH / MEDIUM / LOW) without auto-merging
    """

    def __init__(self):
        self.embedding_service = EmbeddingService()
        cfg = getattr(settings, 'AI_ENGINE_CONFIG', {})
        self.high_threshold = cfg.get('HIGH_THRESHOLD', 0.80)
        self.medium_threshold = cfg.get('MEDIUM_THRESHOLD', 0.60)

    def analyze_material_text(self, raw_description: str) -> Dict[str, Any]:
        normalized = preprocess_description(raw_description)
        specs = extract_specifications(raw_description)
        return {
            'normalized_description': normalized,
            'technical_specifications': specs,
        }

    def detect_candidates(self, materials: List[Any], cross_org_only: bool = True) -> List[Dict[str, Any]]:
        """
        Evaluates all material pairs and returns candidate matches meeting >= medium_threshold
        (or flagged with spec conflicts if semantically close).
        """
        if len(materials) < 2:
            return []

        id_to_text = {
            m.id: (m.normalized_description or preprocess_description(m.original_description))
            for m in materials
        }
        sorted_ids, vectors = self.embedding_service.upsert_materials(id_to_text)
        vec_by_id: Dict[int, np.ndarray] = {
            mid: vectors[idx] for idx, mid in enumerate(sorted_ids)
        }

        candidates: List[Dict[str, Any]] = []
        n = len(materials)
        for i in range(n):
            mat_a = materials[i]
            vec_a = vec_by_id[mat_a.id]
            norm_a = id_to_text[mat_a.id]
            spec_a = mat_a.technical_specifications or extract_specifications(mat_a.original_description)

            for j in range(i + 1, n):
                mat_b = materials[j]
                if cross_org_only and mat_a.organization_id == mat_b.organization_id:
                    continue

                vec_b = vec_by_id[mat_b.id]
                norm_b = id_to_text[mat_b.id]
                spec_b = mat_b.technical_specifications or extract_specifications(mat_b.original_description)

                if exact_normalized_match(norm_a, norm_b):
                    sem_sim = 1.0
                else:
                    sem_sim = semantic_similarity(vec_a, vec_b)

                # Skip obviously unrelated items quickly
                if sem_sim < 0.45:
                    continue

                spec_sim, mismatch_reasons = specification_similarity(spec_a, spec_b)
                cat_sim = category_similarity(mat_a.category, mat_b.category)

                overall = compute_weighted_score(
                    sem_sim=sem_sim,
                    spec_sim=spec_sim,
                    cat_sim=cat_sim,
                    has_spec_conflict=bool(mismatch_reasons),
                )

                # Include if overall >= medium_threshold OR semantically very close with spec conflict (for human review)
                if overall >= self.medium_threshold or (sem_sim >= 0.70 and mismatch_reasons):
                    if overall >= self.high_threshold and not mismatch_reasons:
                        tier = 'HIGH'
                    elif overall >= self.medium_threshold:
                        tier = 'MEDIUM'
                    else:
                        tier = 'LOW'

                    a_id, b_id = (mat_a.id, mat_b.id) if mat_a.id < mat_b.id else (mat_b.id, mat_a.id)
                    candidates.append({
                        'material_a_id': a_id,
                        'material_b_id': b_id,
                        'semantic_similarity': sem_sim,
                        'specification_similarity': spec_sim,
                        'category_similarity': cat_sim,
                        'overall_score': overall,
                        'mismatch_reasons': mismatch_reasons,
                        'confidence_tier': tier,
                    })

        return candidates

