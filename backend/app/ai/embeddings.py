"""Optional, lazily loaded semantic skill matching."""

from collections.abc import Sequence
from dataclasses import dataclass
from importlib import import_module
from typing import Any, Protocol

from app.ai.taxonomy import Taxonomy

_SEMANTIC_ALIAS_COUNT = 3


@dataclass(frozen=True)
class SemanticHit:
    """A semantic match and its source sentence."""

    skill_id: str
    sentence: str
    score: float


class SemanticMatcher(Protocol):
    """Interface implemented by semantic matchers."""

    def match(
        self,
        sentences: Sequence[str],
        existing_skill_ids: set[str],
        threshold: float,
    ) -> list[SemanticHit]:
        """Return at most one new skill for each sentence."""


class NullSemanticMatcher:
    """Default matcher that keeps semantic extraction disabled."""

    def match(
        self,
        sentences: Sequence[str],
        existing_skill_ids: set[str],
        threshold: float,
    ) -> list[SemanticHit]:
        """Return no matches; for example, ``NullSemanticMatcher().match([], set(), .75)``."""
        _ = sentences, existing_skill_ids, threshold
        return []


class SentenceTransformerMatcher:
    """Optional cosine-similarity matcher that loads its model only when constructed."""

    def __init__(self, taxonomy: Taxonomy, model_name: str) -> None:
        """Load descriptors once; for example, ``SentenceTransformerMatcher(taxonomy, name)``."""
        try:
            sentence_transformers = import_module("sentence_transformers")
        except ImportError as error:
            raise RuntimeError(
                "La correspondance sémantique nécessite le paquet sentence-transformers."
            ) from error

        self._model: Any = sentence_transformers.SentenceTransformer(model_name)
        self._util: Any = sentence_transformers.util
        self._descriptor_skill_ids: list[str] = []
        descriptors: list[str] = []
        for skill in taxonomy.skills:
            skill_descriptors = list(
                dict.fromkeys([skill.canonical, *skill.aliases[:_SEMANTIC_ALIAS_COUNT]])
            )
            for descriptor in skill_descriptors:
                self._descriptor_skill_ids.append(skill.id)
                descriptors.append(descriptor)
        self._descriptor_embeddings: Any = self._model.encode(
            descriptors,
            convert_to_tensor=True,
            normalize_embeddings=True,
        )

    def match(
        self,
        sentences: Sequence[str],
        existing_skill_ids: set[str],
        threshold: float,
    ) -> list[SemanticHit]:
        """Return thresholded cosine hits; for example, one sentence can add one skill."""
        if not sentences or not self._descriptor_skill_ids:
            return []

        sentence_embeddings = self._model.encode(
            list(sentences),
            convert_to_tensor=True,
            normalize_embeddings=True,
        )
        similarities = self._util.cos_sim(sentence_embeddings, self._descriptor_embeddings)
        added_skill_ids = set(existing_skill_ids)
        hits: list[SemanticHit] = []
        for sentence_index, sentence in enumerate(sentences):
            scores_by_skill: dict[str, float] = {}
            for descriptor_index, score in enumerate(similarities[sentence_index].tolist()):
                skill_id = self._descriptor_skill_ids[descriptor_index]
                if skill_id in added_skill_ids:
                    continue
                scores_by_skill[skill_id] = max(scores_by_skill.get(skill_id, 0.0), float(score))
            if not scores_by_skill:
                continue
            skill_id, score = min(
                scores_by_skill.items(),
                key=lambda item: (-item[1], item[0]),
            )
            if score >= threshold:
                hits.append(SemanticHit(skill_id, sentence, score))
                added_skill_ids.add(skill_id)
        return hits
