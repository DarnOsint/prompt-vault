"""High-level facade for the Prompt Vault system."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .prompt import Prompt
from .store import SQLiteStore
from .versioning import VersionManager


class PromptVault:
    """Central entry point for saving, loading, versioning, and searching prompts."""

    def __init__(self, db_path: str | Path = "prompt_vault.db"):
        self._store = SQLiteStore(db_path)
        self._version_manager = VersionManager(self._store)

    # -- public API --------------------------------------------------------

    def save(
        self,
        name: str,
        content: str,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        template_vars: list[str] | None = None,
    ) -> Prompt:
        """Save a prompt.  If a prompt with *name* already exists its version
        is incremented automatically."""
        existing = self._store.load_prompt(name)
        version = (existing.version + 1) if existing else 1

        prompt = Prompt(
            name=name,
            content=content,
            version=version,
            tags=tags or [],
            metadata=metadata or {},
            template_vars=template_vars or [],
            created_at=datetime.now(timezone.utc),
        )

        self._store.save_prompt(prompt)
        self._version_manager.create_version(prompt)
        return prompt

    def load(self, name: str) -> Prompt:
        """Load the latest version of a prompt by name.

        Raises ``KeyError`` if the prompt does not exist.
        """
        prompt = self._store.load_prompt(name)
        if prompt is None:
            raise KeyError(f"Prompt '{name}' not found")
        return prompt

    def list(self) -> list[Prompt]:
        """Return all prompts in the vault."""
        return self._store.list_prompts()

    def search(self, query: str) -> list[Prompt]:
        """Search prompts by name, content, or tag substring."""
        return self._store.search_prompts(query)

    def delete(self, name: str) -> bool:
        """Delete a prompt by name.  Returns ``True`` if it existed."""
        return self._store.delete_prompt(name)

    def get_version(self, name: str, version: int | None = None) -> Prompt | list[Prompt]:
        """If *version* is given, return that specific version; otherwise
        return the full version history for the prompt."""
        if version is not None:
            result = self._version_manager.get_version(name, version)
            if result is None:
                raise KeyError(f"Version {version} of '{name}' not found")
            return result
        return self._version_manager.list_versions(name)

    # -- access to sub-systems --------------------------------------------

    @property
    def store(self) -> SQLiteStore:
        return self._store

    @property
    def versions(self) -> VersionManager:
        return self._version_manager

    def close(self) -> None:
        self._store.close()
