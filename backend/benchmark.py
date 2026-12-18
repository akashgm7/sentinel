import json
import statistics
import time
from pathlib import Path

from .knowledge import query_for, rank, search, tokens
from .lab import detect


def evaluate():
    cases = json.loads(Path("benchmarks/cases.json").read_text())
    times = []
    tp = fp = fn = tn = correct = top3 = hits = abstain = unknown = claims = valid = 0
    failed = []
    for case in cases:
        start = time.perf_counter()
        evidence = []
        for x in case["samples"]:
            evidence.append({**x, **detect(x, [10, 13, 15, 19, 21, 24])})
        predicted = any(x["bad"] for x in evidence)
        expected = case["alert"]
        tp += predicted and expected
        fp += predicted and not expected
        fn += not predicted and expected
        tn += not predicted and not expected
        result = rank(evidence)
        docs = search(query_for(evidence))
        times.append((time.perf_counter() - start) * 1000)
        causes = [c["cause"] for c in result]
        answer = case["answer"]
        for c in result:
            claims += 1
            valid += any(
                x["trace"] == c["trace"]
                and c["signal"] in " ".join(tokens(x["message"]))
                for x in evidence
            )
        if answer:
            correct += causes[:1] == [answer]
            top3 += answer in causes[:3]
            hits += any(d["title"] == answer for d in docs)
        else:
            unknown += 1
            abstain += len(result) != 1
        if predicted != expected or (causes[0] if len(result) == 1 else None) != answer:
            failed.append(case["id"])
    n = len(cases) - unknown
    return dict(
        cases=len(cases),
        known=n,
        top1=correct / n,
        top3=top3 / n,
        recall_at_4=hits / n,
        precision=tp / max(tp + fp, 1),
        recall=tp / (tp + fn),
        f1=2 * tp / (2 * tp + fp + fn),
        false_positive_rate=fp / (fp + tn),
        citation_validity=valid / max(1, claims),
        unsupported_signal_rate=1 - valid / max(1, claims),
        abstention=abstain / unknown,
        mean_ms=round(statistics.mean(times), 3),
        p95_ms=round(sorted(times)[int(0.95 * len(times)) - 1], 3),
        tokens=0,
        cost=0,
        failed=failed,
    )


if __name__ == "__main__":
    from .knowledge import seed
    from .store import migrate

    migrate()
    seed()
    print(json.dumps(evaluate(), indent=2))
