"""Deterministic French-language recommendations based on the computed gap."""

from collections import defaultdict

from app.ai.gap_analyzer import GapResult, GapSkill
from app.ai.taxonomy import FieldConfig, Taxonomy

_ACTIVITY_BY_CATEGORY_AND_TYPE: dict[tuple[str, str], str] = {
    ("Bases de données", "default"): "une séance de TP",
    ("DevOps & Cloud", "default"): "un TP de mise en pratique",
    ("Réseaux & Sécurité", "default"): "un atelier pratique",
    ("Web (front/back)", "default"): "un TP de développement",
    ("Développement mobile", "default"): "un mini-projet",
    ("Langages de programmation", "default"): "un exercice de programmation",
    ("Outils", "default"): "une séance de travaux pratiques",
    ("Systèmes d'exploitation", "default"): "un atelier pratique",
    ("IA & Data", "default"): "un mini-projet",
    ("Génie logiciel & méthodes", "default"): "une étude de cas",
    ("*", "concept"): "un chapitre dédié",
    ("*", "method"): "un chapitre dédié",
    ("*", "default"): "une activité pratique",
}
_SEVERITY_ORDER = ("critique", "important", "souhaitable")
_GOOD_ALIGNMENT_GAP_THRESHOLD = 0.25
_PARTIAL_ALIGNMENT_GAP_THRESHOLD = 0.5
_CRITIQUE_TEMPLATES = (
    "Intégrer {skill} au module : compétence présente dans {percentage} des offres "
    "analysées ; par exemple via {activity}.",
    "Renforcer le module avec {skill}, compétence observée dans {percentage} des offres "
    "analysées ; une piste serait {activity}.",
)
_IMPORTANT_TEMPLATES = (
    "Envisager d'introduire {skill} dans les travaux pratiques : compétence présente dans "
    "{percentage} des offres analysées.",
    "Ajouter {skill} aux travaux pratiques : compétence observée dans {percentage} des "
    "offres analysées.",
)


def build_recommendations(
    gap: GapResult,
    taxonomy: Taxonomy,
    config: FieldConfig,
) -> list[str]:
    """Build prioritized French recommendations from a gap result."""
    if gap.gap_rate == 0:
        return [
            "Le module est parfaitement aligné avec les compétences les plus présentes "
            "dans les offres analysées."
        ]

    recommendations = [_overall_assessment(gap.gap_rate)]
    missing_by_severity = {
        severity: [skill for skill in gap.missing if skill.severity == severity]
        for severity in _SEVERITY_ORDER
    }
    for skill in missing_by_severity["critique"]:
        recommendations.append(_critique_recommendation(skill, taxonomy))
    for skill in missing_by_severity["important"]:
        recommendations.append(_important_recommendation(skill))
    recommendations.extend(_group_souhaitable(missing_by_severity["souhaitable"]))
    recommendations.extend(_outdated_recommendations(gap))
    return recommendations[: config.recommendations.max_items]


def _overall_assessment(gap_rate: float) -> str:
    if gap_rate < _GOOD_ALIGNMENT_GAP_THRESHOLD:
        return (
            "Le module présente un bon alignement avec les compétences les plus présentes "
            "dans les offres analysées."
        )
    if gap_rate <= _PARTIAL_ALIGNMENT_GAP_THRESHOLD:
        return (
            "Le module présente un alignement partiel avec les compétences les plus présentes "
            "dans les offres analysées."
        )
    return (
        "Le module présente un écart important avec les compétences les plus présentes "
        "dans les offres analysées."
    )


def _quoted_skill(name: str) -> str:
    return f"« {name} »"


def _percentage(demand: float) -> str:
    return f"{round(demand * 100)}\u00a0%"


def _skill_type(skill: GapSkill, taxonomy: Taxonomy) -> str:
    return next(item.type for item in taxonomy.skills if item.id == skill.skill_id)


def _activity(skill: GapSkill, taxonomy: Taxonomy) -> str:
    skill_type = _skill_type(skill, taxonomy)
    if skill_type in {"concept", "method"}:
        return _ACTIVITY_BY_CATEGORY_AND_TYPE[("*", skill_type)]
    return _ACTIVITY_BY_CATEGORY_AND_TYPE.get(
        (skill.category, "default"),
        _ACTIVITY_BY_CATEGORY_AND_TYPE[("*", "default")],
    )


def _critique_recommendation(skill: GapSkill, taxonomy: Taxonomy) -> str:
    template = _template_for_skill(skill, _CRITIQUE_TEMPLATES)
    return template.format(
        skill=_quoted_skill(skill.canonical),
        percentage=_percentage(skill.demand),
        activity=_activity(skill, taxonomy),
    )


def _important_recommendation(skill: GapSkill) -> str:
    template = _template_for_skill(skill, _IMPORTANT_TEMPLATES)
    return template.format(
        skill=_quoted_skill(skill.canonical),
        percentage=_percentage(skill.demand),
    )


def _template_for_skill(skill: GapSkill, templates: tuple[str, ...]) -> str:
    position = sum(ord(character) for character in skill.skill_id) % len(templates)
    return templates[position]


def _group_souhaitable(skills: list[GapSkill]) -> list[str]:
    grouped: dict[str, list[GapSkill]] = defaultdict(list)
    for skill in skills:
        grouped[skill.category].append(skill)
    recommendations: list[str] = []
    for category in sorted(grouped, key=str.casefold):
        category_skills = sorted(
            grouped[category],
            key=lambda skill: (-skill.demand, skill.canonical.casefold()),
        )
        names = _join_skill_names(category_skills)
        percentages = [_percentage(skill.demand) for skill in category_skills]
        percent_values = {_percent_value(value) for value in percentages}
        if len(percent_values) == 1:
            demand_range = f"à {percentages[0]}"
        else:
            demand_range = (
                f"entre {min(percentages, key=_percent_value)} "
                f"et {max(percentages, key=_percent_value)}"
            )
        recommendations.append(
            f"Pour aller plus loin, présenter brièvement {names} "
            f"({demand_range} des offres analysées)."
        )
    return recommendations


def _join_skill_names(skills: list[GapSkill]) -> str:
    names = [_quoted_skill(skill.canonical) for skill in skills]
    if len(names) < 2:
        return "".join(names)
    if len(names) == 2:
        return " et ".join(names)
    return f"{', '.join(names[:-1])} et {names[-1]}"


def _percent_value(value: str) -> int:
    return int(value.removesuffix("\u00a0%"))


def _outdated_recommendations(gap: GapResult) -> list[str]:
    missing_by_category: dict[str, list[GapSkill]] = defaultdict(list)
    for skill in gap.missing:
        missing_by_category[skill.category].append(skill)

    recommendations: list[str] = []
    for outdated in gap.outdated:
        text = (
            f"Vérifier la pertinence de {_quoted_skill(outdated.canonical)} : "
            "cette compétence est peu présente dans les offres analysées "
            f"({_percentage(outdated.demand)})."
        )
        replacements = sorted(
            missing_by_category.get(outdated.category, []),
            key=lambda skill: (-skill.demand, skill.canonical.casefold()),
        )
        if replacements:
            text = (
                f"{text[:-1]} ; envisager de réduire sa place ou de la remplacer par "
                f"{_quoted_skill(replacements[0].canonical)}."
            )
        recommendations.append(text)
    return recommendations
