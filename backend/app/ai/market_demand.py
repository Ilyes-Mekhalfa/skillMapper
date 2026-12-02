"""Market prevalence calculation with a bounded, thread-safe in-process cache."""

import logging
from collections import Counter, OrderedDict
from dataclasses import dataclass
from datetime import date
from threading import RLock
from time import perf_counter

from app.ai.ads_provider import AdsProvider, AdText
from app.ai.errors import AnalysisError, AnalysisErrorCode
from app.ai.skill_extractor import SkillExtractor
from app.ai.taxonomy import FieldConfig

logger = logging.getLogger(__name__)
_CACHE_MAX_ENTRIES = 4
_CACHE: OrderedDict[tuple[str, str, str], "MarketDemand"] = OrderedDict()
_CACHE_LOCK = RLock()


@dataclass(frozen=True)
class MarketProvenance:
    """Counts and date range describing the source ads."""

    sources: dict[str, int]
    synthetic_ads: int
    date_range: tuple[date, date] | None


@dataclass(frozen=True)
class MarketDemand:
    """Per-skill prevalence for a field's ads and their provenance."""

    ads_count: int
    counts: dict[str, int]
    demand: dict[str, float]
    provenance: MarketProvenance


def clear_cache() -> None:
    """Clear all cached demand values; for example, call before refreshing a local dataset."""
    with _CACHE_LOCK:
        _CACHE.clear()


def compute_demand(
    provider: AdsProvider,
    extractor: SkillExtractor,
    config: FieldConfig,
) -> MarketDemand:
    """Compute ads-level prevalence; ``compute_demand(provider, extractor, config)``."""
    started = perf_counter()
    with _CACHE_LOCK:
        fingerprint = provider.fingerprint()
        cache_key = (config.field, extractor.taxonomy.version, fingerprint)
        cached = _CACHE.get(cache_key)
        if cached is not None:
            _CACHE.move_to_end(cache_key)
            logger.info(
                "Market demand cache hit: ads_count=%d duration_ms=%.1f",
                cached.ads_count,
                (perf_counter() - started) * 1000,
            )
            return cached

        ads = provider.load()
        if len(ads) < config.min_ads:
            raise AnalysisError(
                AnalysisErrorCode.NO_MARKET_DATA,
                f"Pas assez d'offres d'emploi pour ce domaine (minimum : {config.min_ads}).",
                "too_few_ads",
            )

        skill_counts = _count_skills(ads, extractor)
        demand = {skill_id: count / len(ads) for skill_id, count in skill_counts.items()}
        provenance = _build_provenance(ads)
        result = MarketDemand(len(ads), skill_counts, demand, provenance)
        _CACHE[cache_key] = result
        _CACHE.move_to_end(cache_key)
        while len(_CACHE) > _CACHE_MAX_ENTRIES:
            _CACHE.popitem(last=False)

    logger.info(
        "Market demand computed: ads_count=%d duration_ms=%.1f",
        result.ads_count,
        (perf_counter() - started) * 1000,
    )
    return result


def _count_skills(ads: list[AdText], extractor: SkillExtractor) -> dict[str, int]:
    skill_counts: Counter[str] = Counter()
    for skill_ids in extractor.extract_many([ad.text for ad in ads]):
        skill_counts.update(skill_ids)
    return dict(skill_counts)


def _build_provenance(ads: list[AdText]) -> MarketProvenance:
    sources = Counter(ad.source for ad in ads)
    published_dates = [ad.published_at for ad in ads if ad.published_at is not None]
    date_range = (min(published_dates), max(published_dates)) if published_dates else None
    return MarketProvenance(
        sources=dict(sorted(sources.items())),
        synthetic_ads=sources["seed_synthetic"] + sources["synthetic_seed"],
        date_range=date_range,
    )
