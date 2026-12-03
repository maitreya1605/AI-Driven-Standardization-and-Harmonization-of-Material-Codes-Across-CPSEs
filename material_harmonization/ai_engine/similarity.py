from typing import Any, Dict, List, Tuple
import numpy as np
from django.conf import settings
from .specification_extractor import compare_specifications


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    sim = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
    return max(0.0, min(1.0, round(sim, 4)))


def semantic_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    return cosine_similarity(vec_a, vec_b)


def specification_similarity(spec_a: Dict[str, Any], spec_b: Dict[str, Any]) -> Tuple[float, List[str]]:
    return compare_specifications(spec_a, spec_b)


def exact_normalized_match(norm_a: str, norm_b: str) -> bool:
    return bool(norm_a and norm_b and norm_a.strip().lower() == norm_b.strip().lower())


def category_similarity(cat_a: str, cat_b: str) -> float:
    if not cat_a and not cat_b:
        return 0.5
    if not cat_a or not cat_b:
        return 0.3
    return 1.0 if cat_a.strip().lower() == cat_b.strip().lower() else 0.0


def compute_weighted_score(
    *,
    sem_sim: float,
    spec_sim: float,
    cat_sim: float,
    has_spec_conflict: bool = False,
) -> float:
    cfg = getattr(settings, 'AI_ENGINE_CONFIG', {})
    w_sem = cfg.get('WEIGHT_SEMANTIC', 0.50)
    w_spec = cfg.get('WEIGHT_SPEC', 0.40)
    w_cat = cfg.get('WEIGHT_CATEGORY', 0.10)

    total = (w_sem * sem_sim) + (w_spec * spec_sim) + (w_cat * cat_sim)
    # Cap overall score below HIGH threshold when critical specs conflict
    if has_spec_conflict:
        high_thresh = cfg.get('HIGH_THRESHOLD', 0.80)
        total = min(total, high_thresh - 0.05)

    return max(0.0, min(1.0, round(total, 4)))

