"""Prompt usage and quality metrics."""

from __future__ import annotations

from typing import Any

from .store import SQLiteStore


class PromptMetrics:
    """Track usage counts, quality scores, and generate reports."""

    def __init__(self, store: SQLiteStore):
        self._store = store

    def track_usage(self, prompt_name: str) -> None:
        """Record a single usage event for *prompt_name*."""
        self._store.record_metric(prompt_name, "usage", value=1.0)

    def track_quality_score(self, prompt_name: str, score: float) -> None:
        """Record a quality score (0.0 -- 1.0) for a prompt invocation."""
        if not 0.0 <= score <= 1.0:
            raise ValueError("Quality score must be between 0.0 and 1.0")
        self._store.record_metric(prompt_name, "quality", value=score)

    def get_performance_report(self, prompt_name: str) -> dict[str, Any]:
        """Return an aggregated performance report for a prompt.

        Keys:
        - ``total_usage``: number of usage events
        - ``avg_quality``: mean quality score (or ``None`` if no scores)
        - ``min_quality``: lowest recorded quality score
        - ``max_quality``: highest recorded quality score
        - ``quality_count``: number of quality observations
        """
        usage_rows = self._store.get_metrics(prompt_name, "usage")
        quality_rows = self._store.get_metrics(prompt_name, "quality")

        total_usage = len(usage_rows)

        scores = [r["value"] for r in quality_rows if r["value"] is not None]
        if scores:
            avg_quality = round(sum(scores) / len(scores), 4)
            min_quality = round(min(scores), 4)
            max_quality = round(max(scores), 4)
        else:
            avg_quality = None
            min_quality = None
            max_quality = None

        return {
            "prompt_name": prompt_name,
            "total_usage": total_usage,
            "avg_quality": avg_quality,
            "min_quality": min_quality,
            "max_quality": max_quality,
            "quality_count": len(scores),
        }
