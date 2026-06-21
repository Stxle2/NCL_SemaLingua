"""SkaiNetLink `format=sl` provider.

NCL_SkaiNetLink's http_bridge exposes `read&format=raw|compressed|sl`. The `sl`
format is backed here. This is an IN-PROCESS import target — SkaiNetLink calls
these functions directly; there is no network hop to compress a string it
already holds. (A wire-level wrapper, if ever needed, is build_expansion/
bridge-semalingua, NOT this module.)

Two surfaces:
  * flat   — encode_sl / decode_sl : a single line of atoms (quick).
  * crystal — serialize_crystal / parse_crystal : the structured SL.md memory
    crystal per build_instructions/contracts.md §1.

The intelligence of deciding WHAT goes in each section (extracting signal from a
raw transcript) is LLM-driven — see SemaLingua/COMPRESSION-PROMPT.md. This module
owns the deterministic serialize/parse contract, not the extraction.
"""

from __future__ import annotations

from semalingua.codec import Codec

_codec: Codec | None = None


def _get_codec() -> Codec:
    global _codec
    if _codec is None:
        _codec = Codec()
    return _codec


# -- flat surface ---------------------------------------------------------
def encode_sl(text: str, form: str = "code") -> str:
    """Plain text -> SemaLingua `sl` surface. Defaults to token-cheap code form."""
    return _get_codec().encode(text, form=form)


def decode_sl(payload: str) -> str:
    """SemaLingua `sl` surface -> recovered meaning gloss."""
    return _get_codec().decode(payload)


# -- crystal surface ------------------------------------------------------
# Section order and requiredness per NCL_SemaLingua build_instructions/contracts.md §1.
REQUIRED_SECTIONS = ("META", "CORE", "RESONANCE", "GLYPH", "REHYDRATE")
OPTIONAL_SECTIONS = ("LIMINAL", "QUOTES")
SECTION_ORDER = ("META", "CORE", "SIGNAL", "LIMINAL", "QUOTES", "RESONANCE", "GLYPH", "REHYDRATE")


class CrystalError(ValueError):
    pass


def serialize_crystal(sections: dict[str, str]) -> str:
    """Render a memory crystal (SL.md) from a section dict.

    Keys are section names (META, CORE, ...); values are the section body.
    Required sections must be present and non-empty. Output is deterministic:
    sections are emitted in SECTION_ORDER, unknown keys rejected.
    """
    missing = [s for s in REQUIRED_SECTIONS if not sections.get(s, "").strip()]
    if missing:
        raise CrystalError(f"missing required section(s): {', '.join(missing)}")
    unknown = [k for k in sections if k not in SECTION_ORDER]
    if unknown:
        raise CrystalError(f"unknown section(s): {', '.join(unknown)}")

    out: list[str] = []
    for name in SECTION_ORDER:
        body = sections.get(name, "").strip()
        if not body:
            continue
        out.append(f"# {name}")
        out.append(body)
        out.append("")  # blank line between sections
    return "\n".join(out).rstrip() + "\n"


def parse_crystal(text: str) -> dict[str, str]:
    """Parse an SL.md crystal back into a section dict. Inverse of serialize."""
    sections: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if current is not None:
            sections[current] = "\n".join(buf).strip()

    for line in text.splitlines():
        # A section header is "# NAME" where NAME is a known uppercase section.
        if line.startswith("# "):
            candidate = line[2:].strip()
            if candidate in SECTION_ORDER:
                flush()
                current = candidate
                buf = []
                continue
        buf.append(line)
    flush()
    return sections
