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

## format=sl provider

```bash
python3 -c "from semalingua.formats import sl; e=sl.encode_sl('status report all clear'); print(e); print(sl.decode_sl(e))"
```

## CORTEX connector (stub)

The connector must raise `CortexNotConfigured` until the endpoint/auth contract
(packet-cortex-connector-01.md in NCL_SkaiNetLink) is confirmed — it must never
silently no-op.
