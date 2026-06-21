"""SemaLingua codec — register-agnostic semantic encode/decode.

The language (registers) lives in the SemaLingua repo; this package is the
implementation that reads it. The engine does not know what any register
*means* — it loads register files and maps meaning <-> glyph. Adding a
register is a data change, not a code change.
"""

from semalingua.codec import Codec
from semalingua.registers import load_registers, RegisterSet

__all__ = ["Codec", "load_registers", "RegisterSet"]
__version__ = "0.1.0"
