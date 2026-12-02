"""Text cleaning, exact-match normalization, tokenization, and optional lemmatization."""

import importlib
import re
import unicodedata
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.config import Settings

_ZERO_WIDTH_CHARACTERS = "\u180e\u200b\u200c\u200d\u2060\ufeff"
_TECHNICAL_TOKEN = (
    r"(?<![a-z0-9])(?:asp\.net|node\.js|vue\.js|\.net|ci/cd|pl/sql|tcp/ip|c\+\+|c#)" r"(?![a-z0-9])"
)
_TOKEN_PATTERN = re.compile(rf"{_TECHNICAL_TOKEN}|(?<![a-z0-9])[a-z]+(?:'[a-z]+)?|[0-9]+")
_ELISION_PATTERN = re.compile(r"\b(?:qu|l|d|j|n|s|m|t|c)'(?=[a-z])")

FRENCH_STOPWORDS: frozenset[str] = frozenset("""
    a ai ainsi alors apres assez aucun aucune aujourd hui auparavant auquel aussi
    autre autres aux auxquelles auxquels avait avaient avoir avons avez bon ca
    car ce ceci cela celle celles celui cependant certains certaines ces cet cette
    ceux chacun chacune chaque ci comme comment concernant contre d dans debout
    dedans dehors deja depuis derriere desormais dessous dessus devant donc dont
    du durant elle elles en encore entre envers environ es est et etaient etais
    etait etant ete etre eu eux exactement excepte face faire faites faisant font
    hors ici il ils importe je jusque jusqu laquelle lesquelles lequel lesquels
    leur leurs longtemps lorsque lui ma maintenant mais malgre me meme memes mes
    mien mienne miennes miens moins mon moyennant n ne ni non nos notre nous
    nouveau nul o on ont or ou ouf outre parce parfois parmi partant pas pendant
    personne peu peut peuvent peux plusieurs plus plutot pour pourquoi pourtant
    pres presque puisque quand quant que quel quelle quelles quels qui quoi quoique
    sa sans sauf se selon sens sera seraient serait seront ses si sien sienne
    siennes siens sinon soi soit son sont sous souvent sur ta tandis tellement
    tels tes tien tienne tiennes tiens ton tous tout toute toutes toutefois tres tu
    un une unes uns va vers voici voila votre vos vous vu y afin ailleurs au
    autrement avant avec beaucoup bien bientot certes chez combien d abord
    davantage dernier derniere droit enfin ensuite finalement fort grace guere
    habitude haut mieux mille moi multiple neanmoins partout quelconque quelque
    quelques volontairement
    """.split()) | {"aujourd'hui", "d'abord"}  # noqa: SIM905


def normalize_for_matching(text: str) -> str:
    """Normalize alias-match text; for example, ``École C++`` becomes ``ecole c++``."""
    normalized = unicodedata.normalize("NFKC", text).lower().replace("\u2019", "'")
    normalized = unicodedata.normalize("NFD", normalized)
    unaccented = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    return " ".join(unaccented.split())


def clean_pdf_text(text: str) -> str:
    """Clean extracted PDF text; ``program-\\nmation`` becomes ``programmation``."""
    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = cleaned.replace("\u00ad", "").replace("\u00a0", " ")
    cleaned = cleaned.translate({ord(character): None for character in _ZERO_WIDTH_CHARACTERS})
    cleaned = cleaned.replace("\u2018", "'").replace("\u2019", "'")
    cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"')
    cleaned = cleaned.replace("\u2013", " - ").replace("\u2014", " - ")
    cleaned = re.sub(r"(?m)^([ \t]*)[•▪●◦·][ \t]*", r"\1- ", cleaned)
    cleaned = re.sub(
        r"(?<=[A-Za-zÀ-ÖØ-öø-ÿ])-\n[ \t]*(?=[a-zà-öø-ÿ])",
        "",
        cleaned,
    )
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.splitlines()]
    cleaned = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", cleaned).strip()


def tokenize(text: str) -> list[str]:
    """Return accent-free word/technical tokens; ``C'est C++`` yields ``['est', 'c++']``."""
    normalized = unicodedata.normalize("NFKC", text).lower().replace("\u2019", "'")
    normalized = unicodedata.normalize("NFD", normalized)
    normalized = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    without_elisions = _ELISION_PATTERN.sub("", normalized)
    return _TOKEN_PATTERN.findall(without_elisions)


def remove_stopwords(tokens: list[str]) -> list[str]:
    """Remove French function words; ``['avec', 'python']`` yields ``['python']``."""
    return [token for token in tokens if token not in FRENCH_STOPWORDS]


def lemmatize(tokens: list[str], settings: "Settings") -> list[str]:
    """Lemmatize only when enabled; otherwise ``['developpees']`` remains unchanged."""
    if not settings.USE_LEMMATIZATION:
        return tokens

    try:
        spacy = importlib.import_module("spacy")
    except ImportError as error:
        raise RuntimeError("USE_LEMMATIZATION is enabled, but spaCy is not installed.") from error
    try:
        nlp = spacy.load("fr_core_news_sm")
    except OSError as error:
        raise RuntimeError(
            "USE_LEMMATIZATION is enabled, but the spaCy model fr_core_news_sm is not installed."
        ) from error
    document = nlp(" ".join(tokens))
    return [token.lemma_.lower() for token in document]
