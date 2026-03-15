"""A/B testing example for Prompt Vault."""

import random

from prompt_vault import PromptVault, ABTest, PromptMetrics

def main() -> None:
    vault = PromptVault("ab_demo.db")

    # Save two prompt variants
    vault.save(name="cta_a", content="Click here to get started!", tags=["cta"])
    vault.save(name="cta_b", content="Start your free trial now.", tags=["cta"])

    # Set up an A/B test
    ab = ABTest(vault.store)
    test_id = ab.create_test(
        name="CTA experiment",
        variant_a="cta_a",
        variant_b="cta_b",
    )
    print(f"Created A/B test: {test_id}")

    # Simulate 200 trial results
    random.seed(42)
    for _ in range(100):
        ab.record_result(test_id, "a", success=random.random() < 0.45, score=random.uniform(0.3, 0.8))
        ab.record_result(test_id, "b", success=random.random() < 0.55, score=random.uniform(0.4, 0.9))

    # Evaluate
    winner = ab.get_winner(test_id)
    print(f"\nWinner: variant {winner['winner']}")
    print(f"  A success rate: {winner['a']['success_rate']:.2%}")
    print(f"  B success rate: {winner['b']['success_rate']:.2%}")

    sig = ab.statistical_significance(test_id)
    print(f"\nStatistical significance (95% confidence):")
    print(f"  z-score:     {sig['z_score']}")
    print(f"  p-value:     {sig['p_value']}")
    print(f"  significant: {sig['significant']}")

    # Track metrics
    metrics = PromptMetrics(vault.store)
    for _ in range(10):
        metrics.track_usage("cta_a")
        metrics.track_quality_score("cta_a", random.uniform(0.5, 1.0))

    report = metrics.get_performance_report("cta_a")
    print(f"\nPerformance report for 'cta_a':")
    for k, v in report.items():
        print(f"  {k}: {v}")

    vault.close()
    print("\nDone.")


if __name__ == "__main__":
    main()
