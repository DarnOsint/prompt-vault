"""Prompt model definition."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from jinja2 import Environment, BaseLoader, TemplateSyntaxError, UndefinedError
from pydantic import BaseModel, Field


class Prompt(BaseModel):
    """A single versioned prompt."""

    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    name: str
    content: str
    version: int = 1
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    template_vars: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # -- template helpers --------------------------------------------------

    def render(self, **variables: Any) -> str:
        """Render the prompt content with the supplied Jinja2 variables.

        Raises ``ValueError`` if a required template variable is missing or
        the template contains a syntax error.
        """
        env = Environment(loader=BaseLoader(), keep_trailing_newline=True)
        try:
            template = env.from_string(self.content)
        except TemplateSyntaxError as exc:
            raise ValueError(f"Template syntax error: {exc}") from exc
        try:
            return template.render(**variables)
        except UndefinedError as exc:
            raise ValueError(f"Missing template variable: {exc}") from exc

    def validate_vars(self, **variables: Any) -> list[str]:
        """Return a list of template_vars that are *not* present in *variables*.

        An empty list means all required variables have been supplied.
        """
        return [v for v in self.template_vars if v not in variables]
