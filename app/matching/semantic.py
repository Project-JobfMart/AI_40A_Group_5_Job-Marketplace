"""Level 2: Semantic skill similarity using SentenceTransformers all-MiniLM-L6-v2.

Lazily loads sentence-transformers if installed and model files are available.
If offline environments cannot load all-MiniLM-L6-v2 weights, cleanly falls back
to a deterministic character n-gram & token cosine similarity scorer and reports
the active backend explicitly in match explanations.
"""

import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Optional, Tuple


def _cosine_vectors(v1: Iterable[float], v2: Iterable[float]) -> float:
    dot = 0.0
    n1 = 0.0
    n2 = 0.0
    for a, b in zip(v1, v2):
        dot += a * b
        n1 += a * a
        n2 += b * b
    if n1 <= 0.0 or n2 <= 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (math.sqrt(n1) * math.sqrt(n2))))


def _lexical_ngrams(text: str) -> Counter:
    cleaned = re.sub(r"[^a-z0-9+#.\s]", " ", text.lower()).strip()
    tokens = [t for t in cleaned.split() if t]
    counts: Counter = Counter()
    for tok in tokens:
        counts[f"tok:{tok}"] += 2.0
        padded = f"^{tok}$"
        for n in (2, 3):
            for i in range(max(0, len(padded) - n + 1)):
                counts[f"ng:{padded[i : i + n]}"] += 1.0
    return counts


def _lexical_cosine(a: str, b: str) -> float:
    ca = _lexical_ngrams(a)
    cb = _lexical_ngrams(b)
    if not ca or not cb:
        return 0.0
    common = set(ca.keys()) & set(cb.keys())
    dot = sum(ca[k] * cb[k] for k in common)
    n1 = math.sqrt(sum(v * v for v in ca.values()))
    n2 = math.sqrt(sum(v * v for v in cb.values()))
    if n1 == 0.0 or n2 == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (n1 * n2)))


class SemanticSkillScorer:
    """Computes cosine similarity between skill phrases for partial skill credit."""

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        threshold: float = 0.55,
        enable_transformer: bool = True,
    ) -> None:
        self.model_name = model_name
        self.threshold = float(threshold)
        self.enable_transformer = enable_transformer
        self._model = None
        self._load_attempted = False
        self._embedding_cache: Dict[str, List[float]] = {}
        self.backend_name = "lexical-cosine-fallback"

    def _ensure_model(self) -> None:
        if self._load_attempted or not self.enable_transformer:
            return
        self._load_attempted = True
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name, local_files_only=True)
            self.backend_name = f"sentence-transformers/{self.model_name}"
        except Exception:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
                self.backend_name = f"sentence-transformers/{self.model_name}"
            except Exception:
                self._model = None
                self.backend_name = "lexical-cosine-fallback"

    def _embed(self, skill_name: str) -> Optional[List[float]]:
        key = skill_name.strip().lower()
        if key in self._embedding_cache:
            return self._embedding_cache[key]
        self._ensure_model()
        if self._model is None:
            return None
        vec = self._model.encode(skill_name, convert_to_numpy=True).tolist()
        self._embedding_cache[key] = vec
        return vec

    def similarity(self, skill_a: str, skill_b: str) -> float:
        """Return cosine similarity in [0.0, 1.0] between two skill strings."""
        norm_a = " ".join(skill_a.strip().lower().split())
        norm_b = " ".join(skill_b.strip().lower().split())
        if not norm_a or not norm_b:
            return 0.0
        if norm_a == norm_b:
            return 1.0

        vec_a = self._embed(norm_a)
        vec_b = self._embed(norm_b)
        if vec_a is not None and vec_b is not None:
            return round(_cosine_vectors(vec_a, vec_b), 4)
        return round(_lexical_cosine(norm_a, norm_b), 4)

    def best_partial_match(
        self,
        required_skill: str,
        candidate_skills: List[str],
    ) -> Optional[Tuple[str, float, float]]:
        """Find highest semantic candidate skill above threshold.

        Returns (candidate_skill, similarity, partial_credit) or None.
        Partial credit is capped at 0.85 so exact matches (1.0) always rank higher.
        """
        best_cand = None
        best_sim = 0.0
        for cand in candidate_skills:
            sim = self.similarity(required_skill, cand)
            if sim >= self.threshold and sim > best_sim:
                best_sim = sim
                best_cand = cand
        if best_cand is None:
            return None
        credit = round(min(0.85, best_sim * 0.85), 3)
        return best_cand, round(best_sim, 3), credit
