"""Defensive PDF text extraction and section filtering for French syllabi."""

import argparse
import math
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import median
from typing import Any

import pymupdf

from app.ai.errors import AnalysisError, AnalysisErrorCode
from app.ai.text_normalizer import clean_pdf_text, normalize_for_matching
from app.core.config import get_settings

_HEADER_ZONE_FRACTION = 0.10
_FOOTER_ZONE_FRACTION = 0.10
_MAX_CLEANED_CHARACTERS = 500_000
_PAGE_NUMBER_PATTERN = re.compile(
    r"^\s*(page\s*)?\d{1,4}(\s*(/|sur|of)\s*\d{1,4})?\s*$",
    re.IGNORECASE,
)
_DIGITS_PATTERN = re.compile(r"\d")
_LIST_ITEM_PATTERN = re.compile(r"^(?:[-•▪●◦·]\s+|\d+[.)]\s+)")


@dataclass(frozen=True)
class Block:
    """One extracted text block; for example, ``Block(1, 'Objectifs', True)``."""

    page: int
    text: str
    is_heading: bool


@dataclass(frozen=True)
class PdfText:
    """Clean PDF text plus extraction diagnostics and page metadata."""

    blocks: list[Block]
    page_count: int
    removed_lines: list[str]

    @property
    def text(self) -> str:
        """Join text blocks with newlines; ``['A', 'B']`` becomes ``A\\nB``."""
        return "\n".join(block.text for block in self.blocks)

    @property
    def char_count(self) -> int:
        """Return text length; for example, extracted text ``abc`` has 3 characters."""
        return len(self.text)

    @property
    def sections_detected(self) -> bool:
        """Report whether a heading was found; for example, one heading returns true."""
        return any(block.is_heading for block in self.blocks)


@dataclass(frozen=True)
class Section:
    """A heading and its body; for example, ``Section('Objectifs', 'Apprendre.')``."""

    title: str | None
    text: str


@dataclass(frozen=True)
class _Line:
    """Text line metadata used while cleaning and classifying extracted text."""

    page: int
    block_number: int
    text: str
    y0: float
    y1: float
    page_height: float
    font_size: float
    is_bold: bool

    @property
    def in_header_or_footer(self) -> bool:
        return (
            self.y1 <= self.page_height * _HEADER_ZONE_FRACTION
            or self.y0 >= self.page_height * (1 - _FOOTER_ZONE_FRACTION)
        )


def _invalid_pdf(reason: str) -> AnalysisError:
    messages = {
        "not_found": "Le fichier PDF est introuvable.",
        "unreadable": "Le fichier PDF ne peut pas être lu.",
        "not_a_pdf": "Le fichier n'est pas un PDF valide.",
        "corrupt": "Le fichier PDF est endommagé ou invalide.",
        "encrypted": "Le fichier PDF est protégé par mot de passe.",
        "too_many_pages": "Le PDF dépasse le nombre maximal de pages autorisé.",
        "no_pages": "Le PDF ne contient aucune page.",
        "too_much_text": "Le PDF contient trop de texte pour être traité.",
    }
    return AnalysisError(AnalysisErrorCode.INVALID_PDF, messages[reason], reason)


def _candidate_key(text: str) -> str:
    normalized = normalize_for_matching(text)
    return " ".join(_DIGITS_PATTERN.sub("#", normalized).split())


def _line_from_dict(
    line: dict[str, object],
    page_number: int,
    block_number: int,
    page_height: float,
) -> _Line | None:
    spans = line.get("spans")
    if not isinstance(spans, list):
        return None
    text_parts: list[str] = []
    sizes: list[float] = []
    is_bold = False
    for span in spans:
        if not isinstance(span, dict):
            continue
        text = span.get("text")
        if isinstance(text, str):
            text_parts.append(text)
        size = span.get("size")
        if isinstance(size, (int, float)):
            sizes.append(float(size))
        flags = span.get("flags")
        if isinstance(flags, int) and flags & 16:
            is_bold = True
    text = "".join(text_parts).strip()
    bbox = line.get("bbox")
    if not text or not isinstance(bbox, (tuple, list)) or len(bbox) < 4:
        return None
    try:
        y0, y1 = float(bbox[1]), float(bbox[3])
    except (TypeError, ValueError):
        return None
    return _Line(
        page=page_number,
        block_number=block_number,
        text=text,
        y0=y0,
        y1=y1,
        page_height=page_height,
        font_size=median(sizes) if sizes else 0.0,
        is_bold=is_bold,
    )


def _is_repeated_header_footer(lines: list[_Line], page_count: int) -> set[str]:
    if page_count == 1:
        return set()
    threshold = max(2, math.ceil(0.5 * page_count))
    pages_by_candidate: dict[str, set[int]] = {}
    for line in lines:
        if line.in_header_or_footer:
            pages_by_candidate.setdefault(_candidate_key(line.text), set()).add(line.page)
    return {key for key, pages in pages_by_candidate.items() if len(pages) >= threshold}


def _make_blocks(lines: list[_Line], page_count: int) -> tuple[list[Block], list[str]]:
    repeated_lines = _is_repeated_header_footer(lines, page_count)
    removed_lines: list[str] = []
    kept_lines: list[_Line] = []
    for line in lines:
        candidate_key = _candidate_key(line.text)
        if line.in_header_or_footer and (
            _PAGE_NUMBER_PATTERN.fullmatch(line.text) or candidate_key in repeated_lines
        ):
            removed_lines.append(line.text)
        else:
            kept_lines.append(line)

    body_sizes = [
        line.font_size
        for line in kept_lines
        if not line.in_header_or_footer and not line.is_bold and line.font_size > 0
    ]
    median_body_size = median(body_sizes) if body_sizes else 0.0
    blocks: list[Block] = []
    pending: list[_Line] = []

    def flush_pending() -> None:
        if not pending:
            return
        text = clean_pdf_text("\n".join(line.text for line in pending))
        text = " ".join(text.splitlines()).strip()
        if text:
            blocks.append(Block(page=pending[0].page, text=text, is_heading=False))
        pending.clear()

    merged_lines: list[_Line] = []
    line_index = 0
    while line_index < len(kept_lines):
        line = kept_lines[line_index]
        if (
            line.text.strip() in {"-", "•", "▪", "●", "◦", "·"}
            and line_index + 1 < len(kept_lines)
            and kept_lines[line_index + 1].page == line.page
        ):
            next_line = kept_lines[line_index + 1]
            merged_lines.append(replace(next_line, text=f"- {next_line.text}"))
            line_index += 2
            continue
        merged_lines.append(line)
        line_index += 1

    previous_block: tuple[int, int] | None = None
    for line in merged_lines:
        block_key = (line.page, line.block_number)
        starts_list_item = bool(_LIST_ITEM_PATTERN.match(line.text))
        if starts_list_item:
            flush_pending()
            text = clean_pdf_text(line.text)
            if text:
                blocks.append(Block(page=line.page, text=text, is_heading=False))
            previous_block = None
            continue
        is_heading = (median_body_size > 0 and line.font_size >= median_body_size * 1.15) or (
            line.is_bold and len(line.text) <= 80 and not line.text.endswith(".")
        )
        if is_heading:
            flush_pending()
            text = clean_pdf_text(line.text)
            if text:
                blocks.append(Block(page=line.page, text=text, is_heading=True))
            previous_block = None
            continue
        if previous_block is not None and block_key != previous_block:
            flush_pending()
        pending.append(line)
        previous_block = block_key
    flush_pending()
    return blocks, removed_lines


def read_pdf(path: str | Path, *, max_pages: int, min_chars: int) -> PdfText:
    """Extract bounded PDF text; for example, ``read_pdf(path, max_pages=30, min_chars=200)``."""
    pdf_path = Path(path)
    try:
        with pdf_path.open("rb") as source:
            header = source.read(1024)
    except FileNotFoundError as error:
        raise _invalid_pdf("not_found") from error
    except OSError as error:
        raise _invalid_pdf("unreadable") from error
    if b"%PDF-" not in header:
        raise _invalid_pdf("not_a_pdf")

    document: Any = None
    try:
        document = pymupdf.open(pdf_path)  # type: ignore[no-untyped-call]
        if document.is_encrypted:
            raise _invalid_pdf("encrypted")
        page_count = document.page_count
        if page_count == 0:
            raise _invalid_pdf("no_pages")
        if page_count > max_pages:
            raise _invalid_pdf("too_many_pages")

        lines: list[_Line] = []
        has_images = False
        for page_number in range(1, page_count + 1):
            page: Any = document.load_page(page_number - 1)
            page_data = page.get_text("dict")
            for block_number, block in enumerate(page_data.get("blocks", [])):
                if block.get("type") == 1:
                    has_images = True
                    continue
                block_lines = block.get("lines")
                if not isinstance(block_lines, list):
                    continue
                for line in block_lines:
                    parsed_line = _line_from_dict(
                        line,
                        page_number,
                        block_number,
                        float(page.rect.height),
                    )
                    if parsed_line is not None:
                        lines.append(parsed_line)
        blocks, removed_lines = _make_blocks(lines, page_count)
        result = PdfText(blocks, page_count, removed_lines)
        if result.char_count > _MAX_CLEANED_CHARACTERS:
            raise _invalid_pdf("too_much_text")
        if result.char_count < min_chars:
            reason = "no_text_layer" if has_images and not result.text.strip() else "too_short"
            raise AnalysisError(
                AnalysisErrorCode.EMPTY_TEXT,
                "Le PDF ne contient pas de texte exploitable (document scanné ?).",
                reason,
            )
        return result
    except AnalysisError:
        raise
    except (
        OSError,
        RuntimeError,
        ValueError,
        pymupdf.FileDataError,
        pymupdf.EmptyFileError,
    ) as error:
        raise _invalid_pdf("corrupt") from error
    finally:
        if document is not None:
            document.close()


def split_sections(doc: PdfText) -> list[Section]:
    """Split at heading blocks; for example, a heading ``Objectifs`` starts its section."""
    sections: list[Section] = []
    current_title: str | None = None
    current_blocks: list[str] = []
    has_content = False
    for block in doc.blocks:
        if block.is_heading:
            if has_content or current_title is not None:
                sections.append(Section(current_title, "\n".join(current_blocks)))
            current_title = block.text
            current_blocks = []
            has_content = True
        else:
            current_blocks.append(block.text)
            has_content = True
    if has_content:
        sections.append(Section(current_title, "\n".join(current_blocks)))
    return sections


def drop_sections(sections: Sequence[Section], ignored_titles: Sequence[str]) -> list[Section]:
    """Drop ignored titles; for example, ``Prérequis`` is removed for ``['prerequis']``."""
    ignored = [
        normalize_for_matching(title).rstrip(":").strip()
        for title in ignored_titles
        if normalize_for_matching(title).rstrip(":").strip()
    ]
    return [
        section
        for section in sections
        if section.title is None
        or not any(
            normalize_for_matching(section.title).rstrip(":").strip().startswith(title)
            for title in ignored
        )
    ]


def extractable_text(doc: PdfText, ignored_titles: Sequence[str]) -> str:
    """Return non-ignored section text; for example, prerequisite content is omitted."""
    if not doc.sections_detected:
        return doc.text
    text_blocks: list[str] = []
    for section in drop_sections(split_sections(doc), ignored_titles):
        if section.title:
            text_blocks.append(section.title)
        if section.text:
            text_blocks.append(section.text)
    return "\n".join(text_blocks)


def _configure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.ai.pdf_reader")
    parser.add_argument("file", type=Path)
    parser.add_argument("--field", default="it")
    parser.add_argument("--dump", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the PDF CLI; for example, pass a syllabus path with ``--field it``."""
    _configure_stdout()
    arguments = _build_parser().parse_args(argv)
    try:
        from app.ai.taxonomy import load_field_config

        settings = get_settings()
        config = load_field_config(arguments.field)
        pdf = read_pdf(
            arguments.file,
            max_pages=settings.MAX_PDF_PAGES,
            min_chars=config.min_syllabus_chars,
        )
    except AnalysisError as error:
        print(error.message, file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1

    print(f"Pages: {pdf.page_count}")
    print(f"Characters: {pdf.char_count}")
    print(f"Headings: {sum(block.is_heading for block in pdf.blocks)}")
    print(f"Sections detected: {str(pdf.sections_detected).lower()}")
    print("Removed header/footer lines:")
    if pdf.removed_lines:
        for line in pdf.removed_lines:
            print(f"  {line}")
    else:
        print("  none")
    print("Text:")
    print(pdf.text if arguments.dump else pdf.text[:500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
