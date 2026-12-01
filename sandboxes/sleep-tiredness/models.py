"""Fixed, small prediction methods. Training uses only purchased labels."""
import numpy as np

SLEEP = ["minutesAsleep", "minutesAwake", "sleep_efficiency", "sleep_deep_ratio",
         "sleep_light_ratio", "sleep_rem_ratio", "minutesToFallAsleep"]
ACTIVITY = ["steps", "lightly_active_minutes", "moderately_active_minutes", "very_active_minutes"]
FEATURES = SLEEP + ACTIVITY


def predict(train, test, method):
    if not train:
        return np.full(len(test), .5)
    labels = np.array([r["outcome"] for r in train], float)
    overall = float(np.mean(labels))
    by_person = {}
    for r in train:
        by_person.setdefault(r["person"], []).append(r)
    prior = np.array([np.mean([r["outcome"] for r in by_person.get(t["person"], train)]) for t in test])
    if method == "usual":
        return prior
    if method == "persistence":
        return np.array([max(by_person.get(t["person"], train), key=lambda r: r["day"])["outcome"] for t in test])
    if method == "chance":
        return np.full(len(test), .5)
    features = SLEEP if method.endswith("sleep") else FEATURES
    a = np.array([[r["features"].get(c) if r["features"].get(c) is not None else np.nan
                   for c in features] for r in train], float)
    b = np.array([[r["features"].get(c) if r["features"].get(c) is not None else np.nan
                   for c in features] for r in test], float)
    medians = np.array([np.median(col[np.isfinite(col)]) if np.isfinite(col).any() else 0 for col in a.T])
    missing_a, missing_b = ~np.isfinite(a), ~np.isfinite(b)
    a, b = np.where(missing_a, medians, a), np.where(missing_b, medians, b)
    mean, scale = a.mean(axis=0), a.std(axis=0)
    scale[scale < 1e-8] = 1
    a, b = (a - mean) / scale, (b - mean) / scale
    # Person indicators allow a model to learn person-specific levels from its
    # purchased labels, without putting any hidden prior into public features.
    people = sorted(by_person)
    pa = np.array([[float(r["person"] == p) for p in people] for r in train])
    pb = np.array([[float(r["person"] == p) for p in people] for r in test])
    a = np.column_stack([np.ones(len(a)), a, missing_a.astype(float), pa])
    b = np.column_stack([np.ones(len(b)), b, missing_b.astype(float), pb])
    penalty = np.eye(a.shape[1])
    penalty[0, 0] = 0
    if method.startswith("ridge"):
        coef = np.linalg.solve(a.T @ a + penalty, a.T @ labels)
        return np.clip(b @ coef, 0, 1)
    if not method.startswith("logistic"):
        raise ValueError("Unknown fixed method")
    coef = np.zeros(a.shape[1])
    coef[0] = np.log((overall + .01) / (1.01 - overall))
    for _ in range(40):
        probs = 1 / (1 + np.exp(-np.clip(a @ coef, -35, 35)))
        weight = np.maximum(probs * (1 - probs), 1e-6)
        step = np.linalg.solve(a.T @ (weight[:, None] * a) + penalty + np.eye(a.shape[1]) * 1e-8,
                               a.T @ (probs - labels) + penalty @ coef)
        coef -= step
        if np.max(np.abs(step)) < 1e-7:
            break
    return 1 / (1 + np.exp(-np.clip(b @ coef, -35, 35)))


def ranks(values):
    values = np.asarray(values)
    ordered = np.argsort(values, kind="stable")
    result = np.empty(len(values), float)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and values[ordered[end]] == values[ordered[start]]:
            end += 1
        result[ordered[start:end]] = (start + end - 1) / 2
        start = end
    return result


def metrics(rows, predictions):
    truth, predictions = np.array([r["outcome"] for r in rows]), np.asarray(predictions)
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(row["person"], []).append(i)
    correlations = []
    for indices in groups.values():
        a, b = ranks(truth[indices]), ranks(predictions[indices])
        if len(a) < 2 or np.std(a) == 0:
            continue
        correlations.append(float(np.corrcoef(a, b)[0, 1]) if np.std(b) else 0.)
    guess = predictions >= .5
    recalls = [float(np.mean(guess[truth == k] == k)) for k in [0, 1] if np.any(truth == k)]
    return {"within_person_rank": float(np.mean(correlations)) if correlations else None,
            "rank_comparable_people": len(correlations),
            "brier": float(np.mean((predictions - truth) ** 2)),
            "mean_abs_error": float(np.mean(np.abs(predictions - truth))),
            "accuracy": float(np.mean(guess == truth)),
            "balanced_accuracy": float(np.mean(recalls)) if len(recalls) == 2 else None}
