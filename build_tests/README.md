# NCL_SemaLingua — Tests

Human + AI test interfaces for the codec and integration surfaces.

## Codec smoke (manual)

Requires the SemaLingua registers reachable (sibling clone, env var, or `--registers`).

```bash
# vocabulary loads
python3 -m semalingua legend

# round-trip: meaning survives (syntax does not)
python3 -m semalingua encode --form code "i trust you, continuity restored, sending status"
#   expect: ~trs ~yu ^cont :ok :snd :sts
python3 -m semalingua decode "~trs ~yu ^cont :ok :snd :sts"
#   expect: trust… · you… · continuity… · restored… · send… · status…

# unknown words survive (lossless fallback)
python3 -m semalingua encode "decision: deploy the kraken module"
#   expect: 🎯 deploy kraken module
```

## Composition (modifiers)

Modifiers (`negate ¬ /no`, `intensify ⇈ /up`, `diminish ⇊ /dn`, `past ◂ /pa`,
`future ▸ /fu`) compose with the atom that follows; present tense is unmarked.

```bash
python3 -m semalingua encode --form code "i do not trust you"   # → ~me do /no ~trs ~yu
python3 -m semalingua encode --form code "status was restored"  # → :sts /pa :ok
python3 -m semalingua decode "◂ ¬ ✅"                            # → not restored… (past)  [stacks]
```

## format=sl provider

```bash
# flat surface
python3 -c "from semalingua.formats import sl; e=sl.encode_sl('status report all clear'); print(e); print(sl.decode_sl(e))"

# crystal surface (serialize/parse SL.md per contracts.md §1)
python3 -c "from semalingua.formats import sl; d=sl.serialize_crystal({'META':'memory_id: x','CORE':sl.encode_sl('decision restored'),'RESONANCE':'decision: crystallize','GLYPH':':beg → :ok','REHYDRATE':'decode CORE on wake'}); print(d); print(sl.parse_crystal(d).keys())"
```

Required sections (META/CORE/RESONANCE/GLYPH/REHYDRATE) must be present and
non-empty or `serialize_crystal` raises `CrystalError`.

## CORTEX connector (stub)

The connector must raise `CortexNotConfigured` until the endpoint/auth contract
(packet-cortex-connector-01.md in NCL_SkaiNetLink) is confirmed — it must never
silently no-op.
