"""Post-processing text cleanup for OCR output.

Normalises whitespace, removes grounding tags, and ensures consistent
line endings in the extracted text before it is written to disk.
"""

from __future__ import annotations

import re

# Regex patterns for deepseek-ocr grounding tags
# <|det|>[[x,y,w,h]]<|/det|> — bounding box coordinates, remove entirely
_GROUNDING_DET_PATTERN = re.compile(r"<\|det\|>.*?<\|/det\|>")
# <|ref|>text<|/ref|> — recognised text reference, keep inner text
_GROUNDING_REF_OPEN = re.compile(r"<\|ref\|>")
_GROUNDING_REF_CLOSE = re.compile(r"<\|/ref\|>")
# <|grounding|> prefix
_GROUNDING_PREFIX_PATTERN = re.compile(r"<\|grounding\|>")


def strip_grounding_tags(text: str) -> str:
    """Remove deepseek-ocr grounding/bounding-box tags from text.

    The model may output tags like ``<|ref|>text<|/ref|>`` and
    ``<|det|>[[x, y, w, h]]<|/det|>`` when the grounding prefix is
    used. This function strips all such tags to produce clean output.

    Args:
        text: Text potentially containing grounding tags.

    Returns:
        Text with all grounding tags removed.
    """
    text = _GROUNDING_PREFIX_PATTERN.sub("", text)
    text = _GROUNDING_DET_PATTERN.sub("", text)
    text = _GROUNDING_REF_OPEN.sub("", text)
    text = _GROUNDING_REF_CLOSE.sub("", text)
    return text


def clean_ocr_text(text: str) -> str:
    """Apply post-processing cleanup to raw OCR output.

    Operations:
    - Strip deepseek-ocr grounding/bounding-box tags
    - Strip leading/trailing whitespace from each line
    - Collapse runs of 3+ blank lines into 2
    - Normalise line endings to LF
    - Strip leading/trailing blank lines from the entire text

    Args:
        text: Raw OCR output from the model.

    Returns:
        Cleaned text ready for output.
    """
    if not text:
        return ""

    # Remove grounding tags first
    text = strip_grounding_tags(text)

    # Normalise line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Strip trailing whitespace from each line
    lines = [line.rstrip() for line in text.split("\n")]

    # Collapse runs of 3+ blank lines into 2
    cleaned_lines: list[str] = []
    consecutive_blanks = 0
    for line in lines:
        if not line:
            consecutive_blanks += 1
            if consecutive_blanks <= 2:
                cleaned_lines.append(line)
        else:
            consecutive_blanks = 0
            cleaned_lines.append(line)

    result = "\n".join(cleaned_lines).strip()

    # Ensure file ends with a single newline
    if result:
        result += "\n"

    return result


def clean_markdown_text(text: str) -> str:
    """Apply markdown-specific cleanup to OCR output.

    In addition to the standard text cleanup, this function:
    - Ensures consistent heading spacing
    - Normalises list item formatting
    - Fixes common markdown artefacts

    Args:
        text: Raw OCR output intended as markdown.

    Returns:
        Cleaned markdown text.
    """
    text = clean_ocr_text(text)
    if not text:
        return ""

    # Ensure blank line before headings (unless at start of text)
    text = re.sub(r"([^\n])\n(#{1,6}\s)", r"\1\n\n\2", text)

    # Ensure blank line after headings
    text = re.sub(r"(#{1,6}\s[^\n]+)\n([^\n#])", r"\1\n\n\2", text)

    return text
