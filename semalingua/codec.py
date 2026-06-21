"""The codec engine — register-agnostic.

encode: meaning -> compact atom string (glyph or code surface). Drops filler,
        keeps unknown content words verbatim (meaning never lost).
decode: atom string -> recovered MEANING (a gloss, not the original syntax).

Deterministic. No randomness, no obfuscation. Meaning survives; syntax does not.
"""

from __future__ import annotations

import re

from semalingua.registers import RegisterSet, load_registers

# Filler dropped during encoding — meaning survives without these.
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "and", "or", "but", "of", "for", "with", "on", "in", "at", "as",
    "this", "that", "these", "those", "it", "its", "we", "our", "all",
    "has", "have", "had", "will", "would", "can", "could", "please",
}


class Codec:
    def __init__(self, registers: RegisterSet | None = None, registers_path: str | None = None):
        self.r = registers or load_registers(registers_path)

    # -- encode -----------------------------------------------------------
    def encode(self, text: str, form: str = "glyph") -> str:
        """text -> compact atom string. form = 'glyph' or 'code'."""
        if form not in ("glyph", "code"):
            raise ValueError("form must be 'glyph' or 'code'")
        words = re.findall(r"[\w']+", text.lower())
        out: list[str] = []
        i = 0
        while i < len(words):
            matched = False
            # Greedy: longest phrase that matches at position i wins.
            for n in range(min(self.r.max_phrase, len(words) - i), 0, -1):
                atom = self.r.phrases.get(tuple(words[i:i + n]))
                if atom:
                    out.append(atom.glyph if form == "glyph" else atom.code)
                    i += n
                    matched = True
                    break
            if matched:
                continue
            if words[i] not in STOPWORDS:  # unknown content word: keep verbatim
                out.append(words[i])
            i += 1
        return " ".join(out)

    # -- decode -----------------------------------------------------------
    def decode(self, encoded: str) -> str:
        """atom string -> recovered MEANING (gloss, not original syntax)."""
        parts: list[str] = []
        for tok in encoded.split():
            atom = self.r.by_glyph.get(tok) or self.r.by_code.get(tok)
            parts.append(atom.meaning if atom else tok)
        return " · ".join(parts)

    # -- legend -----------------------------------------------------------
    def legend(self) -> str:
        names = {
            "sema": "SemaGlyph — lived concepts",
            "anima": "AnimaGlyph — emotion / relation",
            "luma": "LumaGlyph — abstract / philosophical",
        }
        lines: list[str] = []
        for reg in ("sema", "anima", "luma"):
            atoms = sorted(self.r.of(reg), key=lambda a: a.id)
            if not atoms:
                continue
            lines.append(f"\n=== {names.get(reg, reg)} ===")
            for a in atoms:
                lines.append(f"  {a.glyph}  {a.code:<6} {a.meaning}")
        return "\n".join(lines)
