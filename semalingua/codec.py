"""The codec engine.

encode: meaning -> compact SemaLingua surface (atoms, operators, relations,
        agents; intensifier words -> weight by repetition).
decode: a SemaLingua expression -> recovered MEANING. Full typed-graph grammar:
        nodes, operators (prefix), relations (binary edges), weight (repetition),
        and nesting with ( ). Meaning survives; exact syntax does not.

Deterministic. No randomness, no obfuscation.
"""

from __future__ import annotations

import re

from semalingua.registers import (
    Atom, Operator, Referent, Relation, RegisterSet, SpeechAct, load_registers,
)

# Filler dropped during encoding — meaning survives without these.
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "and", "or", "but", "of", "for", "with", "on", "in", "at", "as",
    "this", "that", "these", "those", "it", "its", "we", "our", "all",
    "has", "have", "had", "will", "would", "can", "could", "please",
}

# Intensifier words -> weight (repetition) applied to the next node.
INTENSIFIERS = {
    "very": 2, "deeply": 2, "strongly": 2, "intensely": 2, "so": 2,
    "extremely": 3, "utterly": 3, "completely": 3,
}


class Codec:
    def __init__(self, registers: RegisterSet | None = None, registers_path: str | None = None):
        self.r = registers or load_registers(registers_path)
        # tokenizer recognizes stance wrappers + nesting + speech-act marks;
        # longest-first so '((' wins over '(' (stance vs nesting).
        specials = sorted(
            {st.open for st in self.r.stances} | {st.close for st in self.r.stances}
            | {"(", ")", "?", "!", "::"},
            key=len, reverse=True,
        )
        self._token_re = re.compile("(" + "|".join(re.escape(t) for t in specials) + ")")
        self._scope: dict[str, list] = {}

    # ====================================================================
    # encode
    # ====================================================================
    def encode(self, text: str, form: str = "glyph") -> str:
        """text -> compact SemaLingua surface. form = 'glyph' or 'code'."""
        if form not in ("glyph", "code"):
            raise ValueError("form must be 'glyph' or 'code'")
        # TYPE axis: a trailing ? or ! in the source becomes the terminal speech-act marker
        stripped = text.rstrip()
        act = "?" if stripped.endswith("?") else ("!" if stripped.endswith("!") else None)
        words = re.findall(r"[\w']+", text.lower())
        out: list[str] = []
        i = 0
        pending_weight = 1
        while i < len(words):
            # intensifier -> weight on the next node
            if words[i] in INTENSIFIERS:
                pending_weight = max(pending_weight, INTENSIFIERS[words[i]])
                i += 1
                continue
            matched = False
            for n in range(min(self.r.max_phrase, len(words) - i), 0, -1):
                hit = self.r.phrases.get(tuple(words[i:i + n]))
                if hit is None:
                    continue
                surface = hit.glyph if form == "glyph" else hit.code
                # weight (repetition) applies only to atom nodes, glyph form
                if pending_weight > 1 and isinstance(hit, Atom) and form == "glyph":
                    surface = surface * pending_weight
                out.append(surface)
                pending_weight = 1
                i += n
                matched = True
                break
            if matched:
                continue
            if words[i] not in STOPWORDS:  # unknown content word: keep verbatim
                out.append(words[i])
            pending_weight = 1
            i += 1
        if act:
            out.append(act)            # terminal speech-act marker
        return " ".join(out)

    # ====================================================================
    # decode  (typed-graph parser -> meaning gloss)
    # ====================================================================
    def decode(self, encoded: str) -> str:
        items, _ = self._parse_seq(self._tokenize(encoded), 0)
        self._scope = {}
        self._collect_binds(items, self._scope)   # LABEL::(…) bindings in scope
        return self._render(items)

    def _collect_binds(self, items, scope):
        for it in items:
            if it[0] == "bind":
                scope[it[1]] = it[2]
                self._collect_binds(it[2], scope)
            elif it[0] == "group":
                self._collect_binds(it[1], scope)
            elif it[0] == "stance":
                self._collect_binds(it[2], scope)

    def _tokenize(self, s: str) -> list[str]:
        return self._token_re.sub(r" \1 ", s).split()

    def _lookup(self, tok: str):
        return self.r.by_glyph.get(tok) or self.r.by_code.get(tok)

    def _node_and_weight(self, tok: str):
        """Resolve a node token -> (item, weight). Detects weight by repetition
        of a single atom glyph (e.g. '◉◉' -> weight 2)."""
        hit = self._lookup(tok)
        if hit is not None:
            return hit, 1
        for a in self.r.atoms:  # weight applies to atoms
            g = a.glyph
            if g and len(tok) > len(g) and len(tok) % len(g) == 0:
                rep = len(tok) // len(g)
                if rep >= 2 and tok == g * rep:
                    return a, rep
        return tok, 1  # unknown word, passes through

    def _is_quantity(self, t: str) -> bool:
        return bool(re.fullmatch(r"\d+", t)) or t in self.r.quant_by_token

    def _apply_qty(self, qty, text: str) -> str:
        if qty is None:
            return text
        if qty == "0":
            return f"no {text}"
        if qty.isdigit():
            return f"{qty} {text}"
        return f"{self.r.quant_by_token.get(qty, qty)} {text}"

    def _parse_seq(self, toks: list[str], i: int):
        """Parse a sequence of items until ')' or end. Returns (items, next_i).
        A quantity prefix (number / * / Æ) binds to the next node or group."""
        items: list[tuple] = []
        pending_qty = None
        while i < len(toks):
            t = toks[i]
            if t == ")" or t in self.r.stance_close:
                i += 1
                break
            if i + 1 < len(toks) and toks[i + 1] == "::":   # binding: LABEL :: ( value )
                label = t
                i += 2
                if i < len(toks) and toks[i] == "(":
                    val, i = self._parse_seq(toks, i + 1)
                elif i < len(toks):
                    base, w = self._node_and_weight(toks[i]); i += 1
                    val = [("node", base, w, [], None)]
                else:
                    val = []
                items.append(("bind", label, val))
                continue
            if len(t) > 1 and t.startswith("@") and t not in self.r.by_code:  # reference @label
                items.append(("ref", t[1:]))
                i += 1
                continue
            if self._is_quantity(t):
                pending_qty = t
                i += 1
                continue
            if t == "(":
                sub, i = self._parse_seq(toks, i + 1)
                items.append(("group", sub, pending_qty))
                pending_qty = None
                continue
            if t in self.r.stance_open:                 # enclosing stance wrapper
                st = self.r.stance_open[t]
                sub, i = self._parse_seq(toks, i + 1)
                items.append(("stance", st, sub))
                pending_qty = None
                continue
            sa = self.r.speech_act_by_token.get(t)      # terminal speech-act mark
            if sa:
                items.append(("act", sa))
                i += 1
                continue
            hit = self._lookup(t)
            if isinstance(hit, Relation):
                items.append(("rel", hit))
                i += 1
                continue
            # collect leading operators, then a node
            ops: list[Operator] = []
            while isinstance(self._lookup(t), Operator):
                ops.append(self._lookup(t))
                i += 1
                if i >= len(toks):
                    break
                t = toks[i]
            if ops and i < len(toks) and toks[i] == "(":     # operators on a whole group: ¬ ( a → b )
                sub, i = self._parse_seq(toks, i + 1)
                items.append(("group", sub, pending_qty, ops))
                pending_qty = None
                continue
            if i >= len(toks) or toks[i] in (")", "("):
                items.append(("node", None, 1, ops, pending_qty))  # dangling operators
                pending_qty = None
                continue
            base, weight = self._node_and_weight(toks[i])
            i += 1
            items.append(("node", base, weight, ops, pending_qty))
            pending_qty = None
        return items, i

    def _render(self, items: list[tuple]) -> str:
        # a trailing speech-act marker is THIS scope's force (Type axis)
        force = None
        if items and items[-1][0] == "act":
            force = items[-1][1]
            items = items[:-1]
        pieces: list[tuple[str, str]] = []  # (kind, text)
        for it in items:
            if it[0] == "stance":                       # enclosing posture
                pieces.append(("node", f"[{it[1].gloss}] {self._render(it[2])}"))
            elif it[0] == "bind":                       # LABEL := (expr)
                pieces.append(("node", f"{it[1]} := {self._render(it[2])}"))
            elif it[0] == "ref":                        # @LABEL dereference
                lab = it[1]
                if lab in self._scope:
                    pieces.append(("node", f"@{lab}(" + self._render(self._scope[lab]) + ")"))
                else:
                    pieces.append(("node", f"@{lab}"))
            elif it[0] == "act":                        # stray non-terminal mark
                continue
            elif it[0] == "group":
                text = f"({self._render(it[1])})"
                for op in reversed(it[3] if len(it) > 3 else []):   # ¬ ( … ) — operator scopes the group
                    text = op.template.format(x=text)
                text = self._apply_qty(it[2] if len(it) > 2 else None, text)
                pieces.append(("node", text))
            elif it[0] == "rel":
                pieces.append(("rel", it[1].connective, it[1].id))
            else:  # node: ("node", base, weight, ops, qty)
                base, weight, ops = it[1], it[2], it[3]
                qty = it[4] if len(it) > 4 else None
                if base is None:
                    text = "…"
                elif isinstance(base, Atom):
                    text = base.meaning
                elif isinstance(base, Referent):
                    text = base.name
                else:
                    text = str(base)
                if weight >= 3:
                    text = f"saturated {text}"
                elif weight == 2:
                    text = f"intense {text}"
                for op in reversed(ops):  # closest operator binds first
                    text = op.template.format(x=text)
                text = self._apply_qty(qty, text)
                pieces.append(("node", text))
        # A run of the same relation is a PATH, not left-nested edges. For ⊳ that is the
        # three-party envelope: A ⊳ X ⊳ B = "A sends X to B".
        merged: list[tuple] = []
        k = 0
        while k < len(pieces):
            p = pieces
            if (k + 4 < len(p) and p[k][0] == "node" and p[k + 2][0] == "node" and p[k + 4][0] == "node"
                    and p[k + 1][0] == "rel" and p[k + 1][2] == "transmits"
                    and p[k + 3][0] == "rel" and p[k + 3][2] == "transmits"):
                merged.append(("node", f"{p[k][1]} sends {p[k + 2][1]} to {p[k + 4][1]}"))
                k += 5
            else:
                merged.append(p[k])
                k += 1
        pieces = merged
        out = ""
        for idx, piece in enumerate(pieces):
            kind, txt = piece[0], piece[1]
            if idx == 0:
                out = txt
            else:
                sep = " · " if (kind == "node" and pieces[idx - 1][0] == "node") else " "
                out += sep + txt
        if force and force.id != "statement":           # statement = unmarked default
            out = f"[{force.gloss}] {out}"
        return out

    # ====================================================================
    # legend
    # ====================================================================
    REGISTER_NAMES = {
        "sema": "SemaGlyph — concepts (denotative)",
        "anima": "AnimaGlyph — emotion / relation (denotative)",
        "luma": "LumaGlyph — state / being (enactive)",
    }

    def legend(self) -> str:
        lines: list[str] = []
        for reg in ("sema", "anima", "luma"):
            atoms = sorted(self.r.of(reg), key=lambda a: a.id)
            if not atoms:
                continue
            lines.append(f"\n=== {self.REGISTER_NAMES.get(reg, reg)} ===")
            for a in atoms:
                lines.append(f"  {a.glyph}  {a.code:<6} {a.meaning}")
        if self.r.relations:
            lines.append("\n=== Relations (typed edges) ===")
            for r in self.r.relations:
                lines.append(f"  {r.glyph}  {r.code:<6} {r.connective}")
        if self.r.operators:
            lines.append("\n=== Operators (meaning) ===")
            for op in self.r.operators:
                lines.append(f"  {op.glyph}  {op.code:<6} {op.template}")
        if self.r.speech_acts:
            lines.append("\n=== Speech acts (TYPE — terminal) ===")
            for a in self.r.speech_acts:
                lines.append(f"  {a.glyph}  {a.code:<6} {a.gloss}")
        if self.r.quantifiers:
            lines.append("\n=== Quantity (prefix; also <n> / 0) ===")
            for q in self.r.quantifiers:
                lines.append(f"  {q.glyph}  {q.code:<6} {q.gloss}")
        if self.r.stances:
            lines.append("\n=== Stance (enclosing wrapper) ===")
            for st in self.r.stances:
                lines.append(f"  {st.open} … {st.close:<3} {st.gloss}")
        if self.r.referents:
            lines.append("\n=== Agents (node namespace) ===")
            for ref in self.r.referents:
                lines.append(f"  {ref.glyph}  {ref.code:<6} {ref.name}")
        if self.r.surfaces:
            active = ", ".join(s.id for s in self.r.surfaces if s.status == "active")
            reserved = ", ".join(s.id for s in self.r.surfaces if s.status != "active")
            lines.append(f"\n=== Surfaces ===\n  active: {active}\n  reserved: {reserved}")
        return "\n".join(lines)
