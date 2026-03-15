"""Version management for prompts."""

from __future__ import annotations

import difflib
from datetime import datetime, timezone

from .prompt import Prompt
from .store import SQLiteStore


class VersionManager:
    """Create, inspect, diff, and rollback prompt versions."""

    def __init__(self, store: SQLiteStore):
        self._store = store

    def create_version(self, prompt: Prompt) -> Prompt:
        """Persist the current state of *prompt* as a new version snapshot."""
        self._store.save_version(prompt)
        return prompt

    def get_version(self, name: str, version: int) -> Prompt | None:
        """Retrieve a specific version of a prompt by name and version number."""
        return self._store.load_version(name, version)

    def list_versions(self, name: str) -> list[Prompt]:
        """Return all stored versions of the prompt with the given *name*."""
        return self._store.list_versions(name)

    def diff(self, name: str, version_a: int, version_b: int) -> str:
        """Return a unified diff between two versions of the same prompt.

        Raises ``ValueError`` if either version cannot be found.
        """
        a = self.get_version(name, version_a)
        b = self.get_version(name, version_b)
        if a is None:
            raise ValueError(f"Version {version_a} of '{name}' not found")
        if b is None:
            raise ValueError(f"Version {version_b} of '{name}' not found")

        diff_lines = difflib.unified_diff(
            a.content.splitlines(keepends=True),
            b.content.splitlines(keepends=True),
            fromfile=f"{name} v{version_a}",
            tofile=f"{name} v{version_b}",
        )
        return "".join(diff_lines)

    def rollback(self, name: str, version: int) -> Prompt:
        """Rollback a prompt to a previous version.

        This creates a *new* version whose content matches the target version,
        so the history remains append-only.

        Raises ``ValueError`` if the target version does not exist.
        """
        target = self.get_version(name, version)
        if target is None:
            raise ValueError(f"Version {version} of '{name}' not found")

        # Determine next version number
        versions = self.list_versions(name)
        next_version = max(v.version for v in versions) + 1 if versions else 1

        rolled_back = Prompt(
            name=name,
            content=target.content,
            version=next_version,
            tags=target.tags,
            metadata={**target.metadata, "rolled_back_from": version},
            template_vars=target.template_vars,
            created_at=datetime.now(timezone.utc),
        )

        self.create_version(rolled_back)
        self._store.save_prompt(rolled_back)
        return rolled_back
