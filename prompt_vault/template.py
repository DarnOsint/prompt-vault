"""Standalone template utilities (thin wrapper around Jinja2)."""

from __future__ import annotations

from typing import Any

from jinja2 import Environment, BaseLoader, TemplateSyntaxError, UndefinedError


class PromptTemplate:
    """Render a prompt string with Jinja2 variables and validate inputs."""

    def __init__(self, template_string: str, required_vars: list[str] | None = None):
        self._template_string = template_string
        self._required_vars: list[str] = required_vars or []
        self._env = Environment(loader=BaseLoader(), keep_trailing_newline=True)

    # ------------------------------------------------------------------

    def render(self, **variables: Any) -> str:
        """Render the template with the given variables.

        Raises ``ValueError`` on missing variables or syntax errors.
        """
        missing = self.validate_vars(**variables)
        if missing:
            raise ValueError(f"Missing required template variables: {missing}")

        try:
            template = self._env.from_string(self._template_string)
        except TemplateSyntaxError as exc:
            raise ValueError(f"Template syntax error: {exc}") from exc

        try:
            return template.render(**variables)
        except UndefinedError as exc:
            raise ValueError(f"Undefined variable during render: {exc}") from exc

    def validate_vars(self, **variables: Any) -> list[str]:
        """Return a list of required variables that are missing from *variables*."""
        return [v for v in self._required_vars if v not in variables]
