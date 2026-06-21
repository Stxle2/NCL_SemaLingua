# Future slot: bridge-semalingua (NOT impl-ready)

A thin HTTP wrapper exposing the SemaLingua codec over the wire, living in
**NCL_SkaiNet-Bridges** as `bridge-semalingua/` on the next free port (`:9879`),
using `bridge-lib`'s protocol (`X-Bridge-Token`, `action: encode|decode`,
`target: text|memory`).

## Why this is deferred

The primary integration is `format=sl`, which is an **in-process import** of this
library inside SkaiNetLink — no network hop needed to compress a string it
already holds. A bridge is only justified when a real **over-the-wire, non-Python
caller** appears (e.g. the browser-edge bridges wanting encode/decode without
bundling the lib).

Per NCL_SkaiNetLink's "no speculative sprawl before contracts stabilize": build
this only when a concrete wire-level caller exists. It is a ~30-line wrapper at
that point — the codec logic stays in this library, never in the bridge.
