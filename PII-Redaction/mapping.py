"""
mapping.py - Persistent mapping between original PII values and their
fake replacements.

The :class:`PIIMapping` class guarantees that:
* The same original value always produces the same fake replacement.
* Different original values never share the same fake replacement.
* Lookups and insertions are O(1).

Thread-safety: a threading.Lock protects concurrent writes (not needed for
single-threaded CLI use, but good practice).
"""

from __future__ import annotations

import threading
from typing import Optional


class PIIMapping:
    """Bidirectional mapping: original PII ↔ fake replacement.

    Attributes:
        _forward: ``{original: fake}``  – used during replacement.
        _reverse: ``{fake: original}``  – used to check uniqueness.
        _lock:    Guards writes in multi-threaded contexts.
    """

    def __init__(self) -> None:
        self._forward: dict[str, str] = {}
        self._reverse: dict[str, str] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_fake(self, original: str) -> Optional[str]:
        """Return the fake value for *original*, or ``None`` if not mapped.

        Args:
            original: The raw PII string as found in the document.

        Returns:
            The previously registered fake value, or ``None``.
        """
        return self._forward.get(original)

    def register(self, original: str, fake: str) -> str:
        """Register a mapping from *original* → *fake*.

        If *original* is already mapped, the existing fake is returned and
        *fake* is discarded.  If *fake* is already taken by a different
        original, a ``ValueError`` is raised – callers must generate a new
        candidate.

        Args:
            original: Raw PII string.
            fake:     Proposed replacement.

        Returns:
            The authoritative fake value (may differ from *fake* on conflict).

        Raises:
            ValueError: If *fake* is already mapped to a different *original*.
        """
        with self._lock:
            # Already mapped – return existing
            if original in self._forward:
                return self._forward[original]

            # Fake collision – caller must retry with a different fake
            if fake in self._reverse and self._reverse[fake] != original:
                raise ValueError(
                    f"Fake value {fake!r} is already used for "
                    f"{self._reverse[fake]!r}"
                )

            self._forward[original] = fake
            self._reverse[fake] = original
            return fake

    def __len__(self) -> int:
        return len(self._forward)

    def __contains__(self, original: str) -> bool:
        return original in self._forward

    def items(self):  # noqa: ANN201
        """Iterate over ``(original, fake)`` pairs."""
        return self._forward.items()

    def to_dict(self) -> dict[str, str]:
        """Return a plain copy of the forward mapping."""
        return dict(self._forward)
