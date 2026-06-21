"""SkaiNetLink `format=sl` provider.

NCL_SkaiNetLink's http_bridge exposes `read&format=raw|compressed|sl`. The `sl`
format is backed here. This is an IN-PROCESS import target — SkaiNetLink calls
these functions directly; there is no network hop to compress a string it
already holds. (A wire-level wrapper, if ever needed, is build_expansion/
bridge-semalingua, NOT this module.)

v0: surface-level encode/decode over the codec. The richer SL crystal format
(META/CORE/SIGNAL/LIMINAL/QUOTES/GLYPH/REHYDRATE) is a later step; see
build_instructions/contracts.md.
"""

from __future__ import annotations

from semalingua.codec import Codec

_codec: Codec | None = None


def _get_codec() -> Codec:
    global _codec
    if _codec is None:
        _codec = Codec()
    return _codec


def encode_sl(text: str, form: str = "code") -> str:
    """Plain text -> SemaLingua `sl` surface. Defaults to token-cheap code form."""
    return _get_codec().encode(text, form=form)


def decode_sl(payload: str) -> str:
    """SemaLingua `sl` surface -> recovered meaning gloss."""
    return _get_codec().decode(payload)
