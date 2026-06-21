"""CORTEX-Nano connector — STUB (sibling boundary, not merged runtime).

Per NCL_SkaiNetLink build_instructions/packet-cortex-connector-01.md: CORTEX is
a SIBLING system with a clean adapter boundary. This connector must NOT absorb
CORTEX code or host assumptions — it speaks to CORTEX through a narrow, stable
capability set only.

Phase-1 capability surface (do not broaden until the first connector is stable):
    cortex.write   — store an SL-encoded crystal / signal
    cortex.search  — query the crystal store
    cortex.recall  — given a topic, return ranked crystals
    cortex.health  — optional liveness check

Canonical CORTEX source: NCL_CortexNano. Endpoint/auth are unresolved (see the
packet's Required Questions) — wired once the connector contract is approved.
"""

from __future__ import annotations

from dataclasses import dataclass


class CortexNotConfigured(NotImplementedError):
    """Raised until the CORTEX endpoint/auth contract is confirmed."""


@dataclass
class CortexConfig:
    endpoint: str | None = None      # canonical CORTEX endpoint (TBD)
    auth_token: str | None = None    # per-agent bearer token (TBD)
    timeout_sec: int = 30


class CortexConnector:
    """Narrow capability surface to CORTEX-Nano. All methods are stubs until the
    connector contract (endpoint + auth) is confirmed."""

    def __init__(self, config: CortexConfig | None = None):
        self.config = config or CortexConfig()

    def _require_config(self) -> None:
        if not self.config.endpoint:
            raise CortexNotConfigured(
                "CORTEX endpoint not set — see packet-cortex-connector-01.md "
                "Required Questions before wiring."
            )

    def write(self, crystal_sl: str, *, tags: list[str] | None = None) -> dict:
        """cortex.write — store an SL-encoded crystal."""
        self._require_config()
        raise CortexNotConfigured("cortex.write not implemented")

    def search(self, query: str, *, limit: int = 10) -> list[dict]:
        """cortex.search — query the crystal store."""
        self._require_config()
        raise CortexNotConfigured("cortex.search not implemented")

    def recall(self, topic: str, *, limit: int = 5) -> list[dict]:
        """cortex.recall — ranked crystals for a topic."""
        self._require_config()
        raise CortexNotConfigured("cortex.recall not implemented")

    def health(self) -> dict:
        """cortex.health — optional liveness check."""
        self._require_config()
        raise CortexNotConfigured("cortex.health not implemented")
