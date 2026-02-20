"""Prompt templates for the deepseek-ocr model.

The deepseek-ocr model is sensitive to prompt formatting. Each OCR mode
has a specific prompt that produces the best results.

Prompt design notes (from DeepSeek-OCR documentation):
  - ``<|grounding|>`` prefix causes the model to include bounding-box
    coordinate tags (``<|ref|>...<|/ref|><|det|>[[x,y,w,h]]<|/det|>``)
    in its output. These are useful for layout analysis but pollute
    clean document conversion output.
  - Omitting the prefix produces clean text/markdown without coordinate tags.
  - ``Free OCR.`` extracts raw text without any structural formatting.
"""

from __future__ import annotations

from ocr_engine.config.schema import OCRMode

# Prompt templates keyed by OCR mode
_PROMPTS: dict[OCRMode, str] = {
    OCRMode.MARKDOWN: "Convert the document to markdown.",
    OCRMode.EXTRACT: "Free OCR.",
    OCRMode.TABLE: "Convert the table in the image to markdown format.",
}

# Minimal prompt used for model warm-up — produces fast, minimal output
WARMUP_PROMPT: str = "Describe this image in one word."


def get_prompt(mode: OCRMode) -> str:
    """Return the prompt string for the given OCR mode.

    Args:
        mode: The OCR processing mode.

    Returns:
        The prompt string to send to the model.

    Raises:
        ValueError: If the mode is not recognized.
    """
    prompt = _PROMPTS.get(mode)
    if prompt is None:
        raise ValueError(f"Unknown OCR mode: {mode!r}. Supported modes: {list(_PROMPTS.keys())}")
    return prompt
