"""A/B testing for prompt variants."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from .store import SQLiteStore


class ABTest:
    """Create and evaluate A/B tests between two prompt variants."""

    def __init__(self, store: SQLiteStore):
        self._store = store

    def create_test(self, name: str, variant_a: str, variant_b: str) -> str:
        """Create a new A/B test and return its unique ID."""
        test_id = uuid.uuid4().hex
        results: dict[str, Any] = {
            "a": {"successes": 0, "trials": 0, "scores": []},
            "b": {"successes": 0, "trials": 0, "scores": []},
        }
        self._store.save_ab_test(
            test_id=test_id,
            name=name,
            variant_a=variant_a,
            variant_b=variant_b,
            results=results,
            created_at=datetime.now(timezone.utc),
        )
        return test_id

    def record_result(
        self,
        test_id: str,
        variant: Literal["a", "b"],
        success: bool,
        score: float | None = None,
    ) -> None:
        """Record an individual trial result for a variant."""
        data = self._store.load_ab_test(test_id)
        if data is None:
            raise ValueError(f"A/B test '{test_id}' not found")

        results: dict[str, Any] = data["results"]
        bucket = results[variant]
        bucket["trials"] += 1
        if success:
            bucket["successes"] += 1
        if score is not None:
            bucket["scores"].append(score)

        self._store.save_ab_test(
            test_id=test_id,
            name=data["name"],
            variant_a=data["variant_a"],
            variant_b=data["variant_b"],
            results=results,
            created_at=datetime.fromisoformat(data["created_at"]),
        )

    def get_winner(self, test_id: str) -> dict[str, Any]:
        """Return the current leading variant along with summary stats.

        Returns a dict with keys: ``winner``, ``a``, ``b``.
        ``winner`` is ``"a"``, ``"b"``, or ``"tie"``.
        """
        data = self._store.load_ab_test(test_id)
        if data is None:
            raise ValueError(f"A/B test '{test_id}' not found")

        results = data["results"]
        rate_a = (
            results["a"]["successes"] / results["a"]["trials"]
            if results["a"]["trials"]
            else 0.0
        )
        rate_b = (
            results["b"]["successes"] / results["b"]["trials"]
            if results["b"]["trials"]
            else 0.0
        )

        if rate_a > rate_b:
            winner = "a"
        elif rate_b > rate_a:
            winner = "b"
        else:
            winner = "tie"

        return {
            "winner": winner,
            "a": {**results["a"], "success_rate": rate_a},
            "b": {**results["b"], "success_rate": rate_b},
        }

    def statistical_significance(self, test_id: str, confidence: float = 0.95) -> dict[str, Any]:
        """Compute a two-proportion z-test for the A/B test results.

        Returns a dict with ``z_score``, ``p_value``, and ``significant``
        (whether the result exceeds the requested *confidence* level).
        """
        data = self._store.load_ab_test(test_id)
        if data is None:
            raise ValueError(f"A/B test '{test_id}' not found")

        results = data["results"]
        n_a = results["a"]["trials"]
        n_b = results["b"]["trials"]

        if n_a == 0 or n_b == 0:
            return {"z_score": 0.0, "p_value": 1.0, "significant": False}

        p_a = results["a"]["successes"] / n_a
        p_b = results["b"]["successes"] / n_b
        p_pool = (results["a"]["successes"] + results["b"]["successes"]) / (n_a + n_b)

        se = math.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b)) if p_pool not in (0.0, 1.0) else 0.0

        z_score = (p_a - p_b) / se if se > 0 else 0.0

        # Two-tailed p-value approximation using the error function
        p_value = 2 * (1 - 0.5 * (1 + math.erf(abs(z_score) / math.sqrt(2))))

        # Map common confidence levels to z thresholds
        z_thresholds = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}
        z_crit = z_thresholds.get(confidence, 1.96)

        return {
            "z_score": round(z_score, 4),
            "p_value": round(p_value, 4),
            "significant": abs(z_score) >= z_crit,
        }
