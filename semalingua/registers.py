"""Lexicon loading — every namespace of the SemaLingua language.

The language data is the source of truth and lives in the SemaLingua repo, not
here. We resolve it via (in priority order):

  1. explicit path argument
  2. SEMALINGUA_REGISTERS environment variable (points at the registers/ dir)
  3. a sibling clone: ../SemaLingua/registers
  4. a vendored fallback inside this package (registers/), if present

Loaded namespaces:
  - registers/*.json  -> Atom        (sema/anima/luma; nodes)
  - agents.json       -> Referent     (the agent node namespace)
  - relations.json    -> Relation     (typed edges)
  - modifiers.json    -> Operator     (meaning operators: negate/past/future)
  - surfaces.json     -> Surface      (rendering modalities; metadata)

This mirrors NCL_SkaiNetLink's profiles + config-path pattern rather than a git
submodule (which the house style avoids).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

# Sigils — must match SemaLingua/SCHEMA.md.
SIGILS = {"sema": ":", "anima": "~", "luma": "^"}
MODIFIER_SIGIL = "/"
RELATION_SIGIL = "="


@dataclass
class Atom:
    id: str
    register: str
    glyph: str
    code: str
    meaning: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class Operator:
    id: str
    glyph: str
    code: str
    template: str  # uses {x} as the slot for the modified thing
    aliases: list[str] = field(default_factory=list)


@dataclass
class Relation:
    id: str
    glyph: str
    code: str
    family: str
    connective: str  # how it reads when decoded ("becomes", "is in", ...)
    semantics: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class Referent:
    """A node from a non-register namespace (e.g. an agent)."""
    id: str
    glyph: str
    code: str
    name: str
    namespace: str


@dataclass
class Surface:
    id: str
    modality: str
    level: str
    status: str


@dataclass
class SpeechAct:
    """Terminal marker — the TYPE of an expression (statement/question/command)."""
    id: str
    glyph: str
    code: str
    gloss: str


@dataclass
class Quantifier:
    """Quantity prefix on a node/group (some/all; numbers are dynamic)."""
    id: str
    glyph: str
    code: str
    gloss: str


@dataclass
class Stance:
    """Enclosing wrapper — the posture/delivery of an expression."""
    id: str
    open: str
    close: str
    gloss: str


@dataclass
class RegisterSet:
    """The full loaded lexicon, with lookup maps.

    by_glyph / by_code / phrases resolve to an Atom | Operator | Relation |
    Referent; callers use isinstance to tell them apart."""

    atoms: list[Atom]
    operators: list[Operator]
    relations: list[Relation]
    referents: list[Referent]
    surfaces: list[Surface]
    speech_acts: list[SpeechAct]
    speech_act_by_token: dict[str, SpeechAct]
    quantifiers: list[Quantifier]
    quant_by_token: dict[str, str]
    stances: list[Stance]
    stance_open: dict[str, Stance]
    stance_close: dict[str, Stance]
    by_glyph: dict[str, object]
    by_code: dict[str, object]
    phrases: dict[tuple[str, ...], object]
    max_phrase: int
    registers: list[str]

    def of(self, register: str) -> list[Atom]:
        return [a for a in self.atoms if a.register == register]


def _candidate_paths(explicit: str | None) -> list[Path]:
    here = Path(__file__).resolve().parent
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    if os.environ.get("SEMALINGUA_REGISTERS"):
        cands.append(Path(os.environ["SEMALINGUA_REGISTERS"]))
    cands.append(here.parent.parent / "SemaLingua" / "registers")
    cands.append(here.parent / "registers")
    return cands


def resolve_registers_dir(explicit: str | None = None) -> Path:
    for c in _candidate_paths(explicit):
        if c.is_dir() and any(c.glob("*.json")):
            return c
    tried = "\n  ".join(str(c) for c in _candidate_paths(explicit))
    raise FileNotFoundError(
        "Could not locate SemaLingua registers. Tried:\n  " + tried + "\n"
        "Set SEMALINGUA_REGISTERS or pass --registers."
    )


def _load_json(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.is_file() else None


def load_registers(path: str | None = None) -> RegisterSet:
    reg_dir = resolve_registers_dir(path)
    root = reg_dir.parent  # SemaLingua repo root: holds the other namespace files

    # --- registers (atoms) -------------------------------------------------
    atoms: list[Atom] = []
    registers: list[str] = []
    for f in sorted(reg_dir.glob("*.json")):
        data = json.loads(f.read_text())
        reg = data["register"]
        registers.append(reg)
        sigil = SIGILS.get(reg)
        for a in data["atoms"]:
            if sigil and not a["code"].startswith(sigil):
                raise ValueError(
                    f"{f.name}: atom '{a['id']}' code '{a['code']}' "
                    f"missing register sigil '{sigil}'"
                )
            atoms.append(Atom(a["id"], reg, a["glyph"], a["code"], a["meaning"], a.get("aliases", [])))

    # --- operators (modifiers.json) ---------------------------------------
    operators: list[Operator] = []
    mdata = _load_json(root / "modifiers.json")
    if mdata:
        for m in mdata.get("modifiers", []):
            if not m["code"].startswith(MODIFIER_SIGIL):
                raise ValueError(f"modifiers.json: '{m['id']}' code missing '{MODIFIER_SIGIL}'")
            operators.append(Operator(m["id"], m["glyph"], m["code"], m["template"], m.get("aliases", [])))

    # --- relations (relations.json) ---------------------------------------
    relations: list[Relation] = []
    rdata = _load_json(root / "relations.json")
    if rdata:
        for r in rdata.get("relations", []):
            if not r["code"].startswith(RELATION_SIGIL):
                raise ValueError(f"relations.json: '{r['id']}' code missing '{RELATION_SIGIL}'")
            relations.append(Relation(
                r["id"], r["glyph"], r["code"], r.get("family", ""),
                r.get("connective", r["id"]), r.get("semantics", ""), r.get("aliases", []),
            ))

    # --- referents: ANY root-level file with kind == "namespace" ----------
    # A new node namespace (agents, cast, systems, ...) is just a new file.
    referents: list[Referent] = []
    for f in sorted(root.glob("*.json")):
        data = _load_json(f)
        if not data or data.get("kind") != "namespace":
            continue
        ns = data.get("namespace", f.stem)
        sigil = data.get("sigil")
        for ref in data.get("referents", []):
            if sigil and not ref["code"].startswith(sigil):
                raise ValueError(
                    f"{f.name}: referent '{ref['id']}' code '{ref['code']}' "
                    f"missing namespace sigil '{sigil}'"
                )
            referents.append(Referent(ref["id"], ref["glyph"], ref["code"], ref.get("name", ref["id"]), ns))

    # --- surfaces (surfaces.json; metadata) -------------------------------
    surfaces: list[Surface] = []
    sdata = _load_json(root / "surfaces.json")
    if sdata:
        for s in sdata.get("surfaces", []):
            surfaces.append(Surface(s["id"], s.get("modality", ""), s.get("level", ""), s.get("status", "")))

    # --- speech acts (speech-acts.json; the TYPE axis) --------------------
    speech_acts: list[SpeechAct] = []
    speech_act_by_token: dict[str, SpeechAct] = {}
    sadata = _load_json(root / "speech-acts.json")
    if sadata:
        for a in sadata.get("acts", []):
            sa = SpeechAct(a["id"], a["glyph"], a["code"], a.get("gloss", a["id"]))
            speech_acts.append(sa)
            speech_act_by_token[sa.glyph] = sa
            speech_act_by_token[sa.code] = sa

    # --- quantifiers (quantifiers.json; quantity prefix) ------------------
    quantifiers: list[Quantifier] = []
    quant_by_token: dict[str, str] = {}
    qdata = _load_json(root / "quantifiers.json")
    if qdata:
        for q in qdata.get("quantifiers", []):
            qf = Quantifier(q["id"], q["glyph"], q["code"], q.get("gloss", q["id"]))
            quantifiers.append(qf)
            quant_by_token[qf.glyph] = qf.gloss
            quant_by_token[qf.code] = qf.gloss

    # --- stances (stances.json; enclosing posture wrappers) ---------------
    stances: list[Stance] = []
    stance_open: dict[str, Stance] = {}
    stance_close: dict[str, Stance] = {}
    stdata = _load_json(root / "stances.json")
    if stdata:
        for s in stdata.get("stances", []):
            st = Stance(s["id"], s["open"], s["close"], s.get("gloss", s["id"]))
            stances.append(st)
            stance_open[st.open] = st
            stance_close[st.close] = st

    # --- lookup maps ------------------------------------------------------
    by_glyph: dict[str, object] = {}
    by_code: dict[str, object] = {}
    phrases: dict[tuple[str, ...], object] = {}

    def register_item(item, glyph, code, aliases):
        by_glyph[glyph] = item
        by_code[code] = item
        for al in aliases:
            phrases.setdefault(tuple(al.lower().split()), item)

    for a in atoms:
        register_item(a, a.glyph, a.code, a.aliases)
    for op in operators:
        register_item(op, op.glyph, op.code, op.aliases)
    for r in relations:
        register_item(r, r.glyph, r.code, r.aliases)
    for ref in referents:
        # an agent's name is its trigger phrase
        register_item(ref, ref.glyph, ref.code, [ref.name])

    max_phrase = max((len(p) for p in phrases), default=1)

    return RegisterSet(
        atoms=atoms,
        operators=operators,
        relations=relations,
        referents=referents,
        surfaces=surfaces,
        speech_acts=speech_acts,
        speech_act_by_token=speech_act_by_token,
        quantifiers=quantifiers,
        quant_by_token=quant_by_token,
        stances=stances,
        stance_open=stance_open,
        stance_close=stance_close,
        by_glyph=by_glyph,
        by_code=by_code,
        phrases=phrases,
        max_phrase=max_phrase,
        registers=registers,
    )
