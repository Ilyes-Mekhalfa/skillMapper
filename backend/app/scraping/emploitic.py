"""Emploitic scraper entry point.

The site listing currently relies on client-side/private content rather than
server-rendered ads, so this module intentionally provides no bypass or parser.
"""

from collections.abc import Iterable

from app.scraping.base import HttpClient, JobAdDTO, Scraper, ScrapeUnavailableError


class EmploiticScraper(Scraper):
    """Emploitic is unavailable until server-rendered listings are confirmed."""

    KEYWORDS = ("développeur", "informatique", "data", "devops", "réseau")

    def __init__(self, http_client: HttpClient) -> None:
        self.http_client = http_client

    def fetch(self, field: str, max_pages: int) -> Iterable[JobAdDTO]:
        del self.http_client, field, max_pages
        raise ScrapeUnavailableError(
            "Emploitic's listing content was not server-rendered in the inspected "
            "pages; live scraping is disabled. Use the CSV importer instead."
        )
