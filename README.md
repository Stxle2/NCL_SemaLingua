# NCL_SemaLingua

**The SemaLingua codec — register-agnostic semantic encode/decode for Agent↔Agent and Agent↔Memory communication.**

This repo is the **implementation** of SemaLingua. The **language definition** (the glyph registers + schema) lives in [Stxle2/SemaLingua](https://github.com/Stxle2/SemaLingua) and is the source of truth; this repo reads it.

> One language, three registers. Meaning survives, syntax need not. Human-readable — not obfuscation.

## The two-repo model

```
SemaLingua        THE LANGUAGE — registers/*.json + SCHEMA.md (source of truth)
   │ read by
   ▼
NCL_SemaLingua    THE CODEC — encode ⇄ decode, + format/connector integrations
```

The registers are three, by the *kind* of meaning they carry (register names are register names only — never brands, never separate repos):

| Register | Encodes | Code sigil |
|----------|---------|------------|
| **SemaGlyph** | lived / concrete concepts | `:` |
| **AnimaGlyph** | emotion / relation | `~` |
| **LumaGlyph** | abstract / philosophical | `^` |

Adding a register is a data change in the SemaLingua repo — **zero codec changes**.

## Codec

```bash
python3 -m semalingua encode "continuity restored, session active"     # → 🌊 ✅ ⚡
python3 -m semalingua encode --form code "status report: all clear"    # → :sts :ok
python3 -m semalingua decode "~trs ~yu ^cont"                          # → meaning gloss
python3 -m semalingua legend                                           # → full vocabulary
python3 -m semalingua serve                                            # → web playground at http://127.0.0.1:8765
```

**Web playground** (`serve`) — a single-page UI with live **encode** and **decode** fields and a clickable glyph palette (grouped by register / relations / operators / agents / cast). Stdlib only, backed by the same `Codec` (no logic duplicated in JS), binds `127.0.0.1`.

Register data is resolved via `--registers`, the `SEMALINGUA_REGISTERS` env var, or a sibling clone at `../SemaLingua/registers` (mirrors SkaiNetLink's profiles pattern — no submodule).

## Integration surfaces

Precise vocabulary (aligned with NCL_SkaiNet conventions — see `build_instructions/contracts.md` §6):

- **format** — `semalingua/formats/sl.py` backs SkaiNetLink's `read&format=sl`. In-process import, no network hop.
- **connector** — `semalingua/connectors/cortex.py` is the CORTEX-Nano *sibling* boundary (`cortex.write/search/recall/health`). Stub until the connector contract is confirmed.
- **bridge** — reserved for HTTP delivery servers. An optional future `bridge-semalingua` is noted in `build_expansion/`.

## Memory Crystal tooling (existing)

This repo also carries the memory-crystal / HISTORY_MAP layer that SemaLingua feeds:

```bash
python3 scripts/build-history-map.py --interactive
python3 scripts/search-crystals.py --query "genesis covenant"
python3 scripts/search-crystals.py --list
```

See `build_instructions/contracts.md` for the crystal + HISTORY_MAP contracts.

## Repo control model

Following the NCL house standard:
- `build_instructions/` — contracts, worker packets, tracks
- `build_expansion/` — future / internal-only ideas, not impl-ready
- `build_tests/` — human + AI test interfaces, fixtures

## Status

**Alpha** — codec functional end-to-end against SemaLingua registers; `format=sl` provider and CORTEX connector stubbed pending wiring.

## License

MIT
