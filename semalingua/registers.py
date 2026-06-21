"""Register loading.

The register data is the source of truth and lives in the SemaLingua repo,
not here. We resolve it via (in priority order):

  1. explicit path argument
  2. SEMALINGUA_REGISTERS environment variable
  3. a sibling clone: ../SemaLingua/registers
  4. a vendored fallback inside this package (registers/), if present

This mirrors NCL_SkaiNetLink's profiles + config-path pattern rather than a
git submodule (which the house style avoids).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

# Register code sigils — must match SemaLingua/SCHEMA.md.
SIGILS = {"sema": ":", "anima": "~", "luma": "^"}


@dataclass
class Atom:
    id: str
    register: str
    glyph: str
    code: str
    meaning: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class RegisterSet:
    """All atoms across all loaded registers, with lookup maps."""

    atoms: list[Atom]
    by_glyph: dict[str, Atom]
    by_code: dict[str, Atom]
    # phrase (tuple of lowercase words) -> atom, for greedy encode matching
    phrases: dict[tuple[str, ...], Atom]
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
    # sibling clone: NCL_SemaLingua/ and SemaLingua/ share a parent
    cands.append(here.parent.parent / "SemaLingua" / "registers")
    # vendored fallback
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


def load_registers(path: str | None = None) -> RegisterSet:
    reg_dir = resolve_registers_dir(path)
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
            atoms.append(
                Atom(
                    id=a["id"],
                    register=reg,
                    glyph=a["glyph"],
                    code=a["code"],
                    meaning=a["meaning"],
                    aliases=a.get("aliases", []),
                )
            )

    by_glyph = {a.glyph: a for a in atoms}
    by_code = {a.code: a for a in atoms}
    phrases: dict[tuple[str, ...], Atom] = {}
    for a in atoms:
        for al in a.aliases:
            phrases[tuple(al.lower().split())] = a
    max_phrase = max((len(p) for p in phrases), default=1)

    return RegisterSet(
        atoms=atoms,
        by_glyph=by_glyph,
        by_code=by_code,
        phrases=phrases,
        max_phrase=max_phrase,
        registers=registers,
    )
