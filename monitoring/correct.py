"""Bias-corrected failure prevalence for a monitoring period."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np


def corrected_mode_prevalence(
    sample_preds: Sequence[int],
    test_labels: Sequence[int],
    test_preds: Sequence[int],
    confidence: float = 0.95,
    bootstrap_iterations: int = 20000,
    seed: int | None = 7,
) -> dict[str, Any]:
    """Bias-corrected live prevalence for one mode from sampled verdicts.

    The contract, precisely:

      1. ``raw`` is the uncorrected flag rate: ``mean(sample_preds)``.
      2. Compute the frozen judge's failure sensitivity and pass specificity
         from ``test_labels`` and ``test_preds``. Both use the monitoring
         convention that 1 means a failure is present. Failure sensitivity is
         the flagged fraction of human-labeled failures. Pass specificity is
         the unflagged fraction of human-labeled passes.
      3. Compute the Rogan-Gladen point estimate, then resample the held-out
         records and sampled predictions to obtain a percentile-bootstrap
         interval. Use a seeded NumPy generator so the committed result is
         reproducible.
      4. Resample the monitoring predictions and the paired held-out records
         independently with replacement. Keep their original sample sizes.
         Discard a draw if the correction cannot be computed. Clamp each
         retained estimate to [0, 1], then take the percentile interval.
         Raise ``ValueError`` if no replicate is valid.

    Args:
        sample_preds: the judge's 0/1 verdicts over the UNIFORM BASE sample
            only (never the risk strata; they are biased toward failure by
            design).
        test_labels: human labels for the frozen Homework 5 judge's test
            split.
        test_preds: the frozen judge's predictions on that test split.
        confidence: interval confidence level.
        bootstrap_iterations: number of percentile-bootstrap replicates.
        seed: numpy seed for a reproducible interval; None leaves the RNG
            untouched.

    Returns:
        {"raw", "corrected", "ci_low", "ci_high", "confidence",
         "failure_sensitivity", "pass_specificity", "n_sample"}
        with "corrected" clamped to [0, 1] and rates rounded to 4 places.

    Raises:
        ValueError: if an input is empty, the held-out inputs have different
            lengths, a value is not 0 or 1, a class is absent, the judge is
            missing a usable correction, or no bootstrap replicate is valid.
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if len(test_labels) != len(test_preds):
        raise ValueError("test_labels and test_preds must have the same length")
    for name, values in (
        ("sample_preds", sample_preds),
        ("test_labels", test_labels),
        ("test_preds", test_preds),
    ):
        if len(values) == 0:
            raise ValueError(f"{name} is empty")
        if any(value not in (0, 1) for value in values):
            raise ValueError(f"{name} must contain only 0 and 1")
    sample = np.asarray(sample_preds, dtype=float)
    labels = np.asarray(test_labels, dtype=int)
    preds = np.asarray(test_preds, dtype=float)
    if labels.min() == labels.max():
        raise ValueError("test_labels needs at least one failure and one pass")

    raw = sample.mean()
    sensitivity = preds[labels == 1].mean()
    specificity = 1 - preds[labels == 0].mean()
    if sensitivity + specificity <= 1:
        raise ValueError("the judge is no better than chance; no correction is possible")
    corrected = np.clip((raw + specificity - 1) / (sensitivity + specificity - 1), 0, 1)

    # One row per replicate. The held-out label and prediction stay paired.
    rng = np.random.default_rng(seed)
    raw_b = rng.choice(sample, size=(bootstrap_iterations, len(sample))).mean(axis=1)
    rows = rng.integers(0, len(labels), size=(bootstrap_iterations, len(labels)))
    labels_b, preds_b = labels[rows], preds[rows]
    failures = labels_b.sum(axis=1)
    passes = len(labels) - failures
    with np.errstate(divide="ignore", invalid="ignore"):
        sensitivity_b = (preds_b * labels_b).sum(axis=1) / failures
        specificity_b = ((1 - preds_b) * (1 - labels_b)).sum(axis=1) / passes
        power = sensitivity_b + specificity_b - 1
        estimates = (raw_b + specificity_b - 1) / power
    # Discard a draw with an absent class or a judge no better than chance.
    estimates = estimates[(failures > 0) & (passes > 0) & (power > 1e-12)]
    if estimates.size == 0:
        raise ValueError("no bootstrap replicate is valid")
    tail = (1 - confidence) / 2
    ci_low, ci_high = np.quantile(np.clip(estimates, 0, 1), [tail, 1 - tail])

    return {
        "raw": round(float(raw), 4),
        "corrected": round(float(corrected), 4),
        "ci_low": round(float(ci_low), 4),
        "ci_high": round(float(ci_high), 4),
        "confidence": confidence,
        "failure_sensitivity": round(float(sensitivity), 4),
        "pass_specificity": round(float(specificity), 4),
        "n_sample": len(sample),
    }
