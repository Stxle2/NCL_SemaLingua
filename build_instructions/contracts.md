# NCL_SemaLingua — Contracts

## 1. Memory Crystal Contract

A memory crystal is a single SL.md file.

### Required Sections

```
# META
- memory_id: <unique_string>
- decision: crystallize
- target: MEMORY_CRYSTAL
- layer: MEMORY_CRYSTAL

# CORE
<SL-compressed essence — 1-3 lines>

# RESONANCE
- decision: crystallize
- target: MEMORY_CRYSTAL

# GLYPH
<glyph flow, e.g. "chat→memory-shard→cortex">

# REHYDRATE
<instructions for future recall>
```

### Optional Sections

```
# LIMINAL
<open questions, unresolved tensions>

# QUOTES
<key verbatim exchanges>
```

## 2. HISTORY_MAP Index Contract

```json
{
  "library_metaphor": "summary-index with full-context retrieval",
  "entries": [
    {
      "memory_id": "mem_unique_id",
      "summary": "SL-compressed essence — fast-scan content",
      "tags": ["tag1", "tag2"],
      "significance": "high|medium|low",
      "remember_priority": "high|medium|low",
      "forget_priority": "high|medium|low",
      "retention_score": 0.0,
      "decay_factor": 0.9,
      "artifact_path": "memories/<id>/SL.md",
      "source_path": "memories/<id>/RAW.md"
    }
  ]
}
```

### Scoring

```
score = rpw * df^cycles - fpw * 0.1
```

| Level | Remember Weight | Forget Weight |
|-------|----------------|---------------|
| high  | 1.0            | 0.1           |
| medium | 0.5           | 0.5           |
| low   | 0.1            | 0.9           |

| Decay | Rate | Use Case |
|-------|------|----------|
| 0.9   | Slow | Genesis events, major decisions |
| 0.5   | Medium | Project milestones |
| 0.1   | Fast | Ephemeral notes |

## 3. Integration Points

- **LumaTeam**: loads HISTORY_MAP as layer 5 of continuity stack (SOUL → PRINCIPLES → CORE → GOALS/WISHES → HISTORY MAP → HISTORY NEW → ACTIVE CONTEXT)
- **CORTEX-Nano**: reads crystals for local recall
- **NCL_SkaiNetLink**: transports crystals between agents

## 4. Register Contract

The SemaLingua language is defined as data in the **SemaLingua repo** (`registers/*.json` + `SCHEMA.md`), the source of truth. This repo's codec reads it; it does not redefine it.

- One language, three **registers** by content kind: `sema` (lived/concrete), `anima` (emotion/relation), `luma` (abstract/philosophical).
- Register names are register names only — never brands, never repos.
- Each atom: `id, glyph, code, meaning, aliases`. The `code` surface is prefixed by a register sigil — `sema=:`, `anima=~`, `luma=^` — so ASCII output self-identifies its register without the dictionary.
- A new register = a new file. The codec is register-agnostic; adding a register is a data change, not a code change.
- Register data is resolved by the codec via path config (`--registers` / `SEMALINGUA_REGISTERS` / sibling `../SemaLingua/registers`), mirroring SkaiNetLink's profiles pattern — **not** a git submodule.

## 5. Codec Contract

`python3 -m semalingua` exposes the engine:

- `encode <text> [--form glyph|code]` — meaning → atoms. Drops filler; keeps unknown content words verbatim (meaning is never lost).
- `decode <atoms>` — atoms → recovered **meaning** (a gloss). Meaning survives; exact syntax does not.
- `legend` — print the loaded register vocabulary.

**Typed-graph grammar (implemented).** `decode` is a full recursive-descent parser over the triple grammar:
- **nodes** — atoms (sema/anima/luma), agent referents, or unknown words (passthrough)
- **operators** — `¬ ◂ ▸` prefix the following node (stack; closest binds first)
- **weight** — repetition of an atom glyph (`◉◉` → intense, `◉◉◉` → saturated)
- **relations** — binary edges rendered by `connective` (`⛔ → ✅` → "blocked becomes restored")
- **nesting** — `( … )` groups a sub-expression as a node (`⚡ ⊳ (⛔→✅) ⊳ 🌊`)

`encode` also recognizes relation aliases ("becomes"→`→`) and intensifier words ("very"→weight). Tests: `tests/test_codec.py` (13 cases; run `python3 tests/test_codec.py`).

Guarantees: deterministic (same input + registers → same output), human-readable, **not obfuscation**.

## 6. Codec Integration Surfaces

Precise vocabulary (matches NCL_SkaiNet conventions — do not conflate):

- **format** → `semalingua/formats/sl.py` backs SkaiNetLink's `read&format=sl`. In-process import; no network hop.
- **connector** → `semalingua/connectors/cortex.py` is the CORTEX-Nano *sibling* boundary (`cortex.write/search/recall/health`). Narrow surface; does not absorb CORTEX code.
- **bridge** → reserved term for HTTP delivery servers (chrome/playwright/mbp in NCL_SkaiNet-Bridges). A `bridge-semalingua` is an *optional future* thin HTTP wrapper over this library — see `build_expansion/bridge-semalingua.md`.
