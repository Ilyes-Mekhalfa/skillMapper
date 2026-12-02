"""Validated job-ad transfer objects and shared HTTP helpers for scrapers."""

import hashlib
import logging
import random
import re
import time
import unicodedata
from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import date
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from pydantic import BaseModel, ConfigDict, Field, field_validator

logger = logging.getLogger(__name__)

USER_AGENT = "SkillMapperBot/0.1 (student project, ESI-SBA; contact: {contact})"
EMAIL_RE = re.compile(r"(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)")


class JobAdDTO(BaseModel):
    """A validated job advertisement before it is persisted."""

    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=255)
    company: str | None = Field(default=None, max_length=255)
    location: str | None = Field(default=None, max_length=255)
    published_at: date | None = None
    url: str | None = Field(default=None, max_length=2048)
    description: str = Field(min_length=50)

    @field_validator("source", "title", "description", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("company", "location", "url", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value


def clean_description(text: str) -> str:
    """Remove HTML remnants, personal contact details, and excess whitespace."""
    from html import unescape

    cleaned = re.sub(r"<[^>]*>", " ", text)
    cleaned = unescape(cleaned)
    cleaned = EMAIL_RE.sub("", cleaned)
    cleaned = PHONE_RE.sub("", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def compute_content_hash(dto: JobAdDTO) -> str:
    """Return the stable hash shared by all sources for one normalized ad."""
    raw = f"{dto.title}|{dto.company or ''}|{dto.description}"
    normalized = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"\s+", " ", normalized).strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class ScrapeBlockedError(RuntimeError):
    """Raised when a source rejects scraping or becomes login/captcha-walled."""


class ScrapeUnavailableError(RuntimeError):
    """Raised when a source has no server-rendered listing suitable for scraping."""


class HttpClient:
    """Polite, robots-aware HTTP helper for server-rendered public pages."""

    def __init__(
        self,
        *,
        contact: str,
        delay_min: float = 2.0,
        delay_max: float = 5.0,
        timeout: float = 15.0,
    ) -> None:
        self.contact = contact.strip() or "not-configured"
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.timeout = timeout
        self._client = httpx.Client(
            timeout=httpx.Timeout(timeout),
            headers={"User-Agent": USER_AGENT.format(contact=self.contact)},
            follow_redirects=True,
        )
        self._robots: dict[str, RobotFileParser] = {}
        self._last_request = 0.0

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "HttpClient":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def robots_allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        robots = self._robots.get(origin)
        if robots is None:
            robots_url = urljoin(origin, "/robots.txt")
            robots = RobotFileParser(robots_url)
            robots.set_url(robots_url)
            try:
                response = self._client.get(robots_url)
                if response.status_code == 200:
                    robots.parse(response.text.splitlines())
                elif response.status_code in (401, 403):
                    raise ScrapeBlockedError("The source requires authentication.")
                else:
                    robots.parse([])
            except httpx.HTTPError as error:
                raise ScrapeBlockedError(
                    f"Could not check robots.txt: {type(error).__name__}."
                ) from error
            self._robots[origin] = robots
        allowed = robots.can_fetch(USER_AGENT.format(contact=self.contact), url)
        if not allowed:
            logger.warning("URL disallowed by robots.txt: host=%s", parsed.netloc)
        return allowed

    def get(self, url: str) -> httpx.Response:
        if not self.robots_allowed(url):
            raise ScrapeBlockedError("URL is disallowed by robots.txt.")
        elapsed = time.monotonic() - self._last_request
        remaining = self.delay_min - elapsed
        if remaining > 0:
            time.sleep(remaining)
        else:
            time.sleep(random.uniform(self.delay_min, self.delay_max))

        for attempt in range(3):
            try:
                self._last_request = time.monotonic()
                response = self._client.get(url)
            except httpx.TimeoutException:
                if attempt == 2:
                    raise ScrapeBlockedError("The source timed out after 3 attempts.") from None
                time.sleep(2**attempt)
                continue
            except httpx.HTTPError as error:
                raise ScrapeBlockedError(
                    f"Network request failed: {type(error).__name__}."
                ) from error

            if response.status_code in (401, 403):
                raise ScrapeBlockedError(
                    "The source returned 401/403; authentication and captcha "
                    "bypass are not allowed."
                )
            captcha_markers = ("captcha", "verify you are human", "login wall")
            page_text = response.text.casefold()
            if any(marker in page_text for marker in captcha_markers):
                raise ScrapeBlockedError("A captcha or login wall was detected.")
            if response.status_code in (429, *range(500, 600)):
                if attempt == 2:
                    raise ScrapeBlockedError(
                        f"The source returned HTTP {response.status_code} after 3 attempts."
                    )
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = float(retry_after) if retry_after is not None else 2**attempt
                except ValueError:
                    delay = 2**attempt
                time.sleep(delay)
                continue
            response.raise_for_status()
            return response
        raise ScrapeBlockedError("The source request could not be completed.")


class Scraper(ABC):
    """Source-specific scraper contract."""

    @abstractmethod
    def fetch(self, field: str, max_pages: int) -> Iterable[JobAdDTO]:
        """Fetch and parse advertisements for one field."""
