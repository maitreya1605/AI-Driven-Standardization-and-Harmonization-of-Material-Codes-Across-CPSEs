from typing import Dict, List
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine_similarity


def cluster_embeddings(
    material_ids: List[int],
    vectors: np.ndarray,
    eps: float = 0.25,
    min_samples: int = 2,
) -> Dict[int, List[int]]:
    """
    Clusters material embeddings using DBSCAN over cosine distance.
    Returns {cluster_label: [material_id, ...]} excluding noise (-1).
    """
    if len(material_ids) < 2 or vectors.shape[0] < 2:
        return {}

    sim_matrix = sk_cosine_similarity(vectors)
    dist_matrix = np.clip(1.0 - sim_matrix, 0.0, 2.0)

    db = DBSCAN(eps=eps, min_samples=min_samples, metric='precomputed')
    labels = db.fit_predict(dist_matrix)

    clusters: Dict[int, List[int]] = {}
    for mid, label in zip(material_ids, labels):
        if label != -1:
            clusters.setdefault(int(label), []).append(int(mid))
    return clusters

