"""The codec engine — register-agnostic.

encode: meaning -> compact atom string (glyph or code surface). Drops filler,
        keeps unknown content words verbatim (meaning never lost).
decode: atom string -> recovered MEANING (a gloss, not the original syntax).

Deterministic. No randomness, no obfuscation. Meaning survives; syntax does not.
"""

from __future__ import annotations

import re

from semalingua.registers import Atom, Modifier, RegisterSet, load_registers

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
        """text -> compact atom/modifier string. form = 'glyph' or 'code'.

        Atoms and modifiers share the greedy matcher; a modifier emits its glyph/
        code in place, binding to whatever it precedes."""
        if form not in ("glyph", "code"):
            raise ValueError("form must be 'glyph' or 'code'")
        words = re.findall(r"[\w']+", text.lower())
        out: list[str] = []
        i = 0
        while i < len(words):
            matched = False
            # Greedy: longest phrase that matches at position i wins.
            for n in range(min(self.r.max_phrase, len(words) - i), 0, -1):
                hit = self.r.phrases.get(tuple(words[i:i + n]))
                if hit:
                    out.append(hit.glyph if form == "glyph" else hit.code)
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
        """atom/modifier string -> recovered MEANING (gloss, not syntax).

        Pending modifiers compose onto the next atom/word via their templates;
        they stack (innermost = closest to the atom)."""
        parts: list[str] = []
        pending: list[Modifier] = []
        for tok in encoded.split():
            hit = self.r.by_glyph.get(tok) or self.r.by_code.get(tok)
            if isinstance(hit, Modifier):
                pending.append(hit)
                continue
            base = hit.meaning if isinstance(hit, Atom) else tok
            for m in reversed(pending):  # closest modifier binds first
                base = m.template.format(x=base)
            pending.clear()
            parts.append(base)
        if pending:  # trailing modifiers with nothing to bind — surface them raw
            parts.extend(m.template.format(x="…") for m in pending)
        return " · ".join(parts)

    # -- legend -----------------------------------------------------------
    def legend(self) -> str:
        names = {
            "sema": "SemaGlyph — concepts (denotative)",
            "anima": "AnimaGlyph — emotion / relation (denotative)",
            "luma": "LumaGlyph — state / being (enactive)",
        }
        lines: list[str] = []
        for reg in ("sema", "anima", "luma"):
            atoms = sorted(self.r.of(reg), key=lambda a: a.id)
            if not atoms:
                continue
            lines.append(f"\n=== {names.get(reg, reg)} ===")
            for a in atoms:
                lines.append(f"  {a.glyph}  {a.code:<6} {a.meaning}")
        if self.r.modifiers:
            lines.append("\n=== Modifiers (compose with next atom) ===")
            for m in self.r.modifiers:
                lines.append(f"  {m.glyph}  {m.code:<6} {m.template}")
        return "\n".join(lines)
