"""Fixed French report labels and the neutral report palette."""

PALETTE = {
    "primary": "#4A6782",
    "dark": "#263746",
    "grey": "#6B7280",
    "light": "#F2F5F7",
    "border": "#CBD5E0",
    "warning": "#FFF1D6",
    "warning_border": "#C79432",
    "critical": "#F4C7C3",
    "important": "#FCE3A9",
    "recommended": "#DDE8F2",
}

SCOPE_LABELS = {
    "all": "Marché IT global",
    "categories_touched": "Comparaison limitée aux catégories abordées par le module",
}

METHODOLOGY = (
    "Le taux d’écart pondéré compare les compétences présentes dans le syllabus "
    "avec leur demande dans les offres analysées. Les demandes sont agrégées "
    "par compétence, puis pondérées selon le périmètre retenu."
)

DECISION_LIMIT = (
    "Ce rapport appuie une décision pédagogique : il ne remplace pas le "
    "jugement de l’équipe enseignante."
)

LOW_DEMAND_NOTICE = (
    "Peu demandées dans les offres analysées : à vérifier, ce n’est pas une "
    "preuve d’obsolescence."
)
