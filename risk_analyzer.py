
from collections import defaultdict


BASE_SCORES = {
    "Nagging": 25,
    "Obstruction": 60,
    "Sneaking": 55,
    "Interface Interference": 35,
    "Forced Action": 50
}


def get_risk_level(score):

    if score >= 65:
        return "High"

    elif score >= 35:
        return "Medium"

    else:
        return "Low"


def analyze_risk(results):

    grouped = defaultdict(list)

    for item in results:
        grouped[item["pattern"]].append(item)

    analyzed_results = []

    category_scores = {}

    for pattern, findings in grouped.items():

        base_score = BASE_SCORES.get(pattern, 20)

        evidence_count = len({
            item["evidence"].lower()
            for item in findings
        })

        interface_count = sum(
            item["source"] == "Interface Element"
            for item in findings
        )

        evidence_bonus = min(
            max(evidence_count - 1, 0) * 5,
            20
        )

        interface_bonus = min(
            interface_count * 10,
            20
        )

        score = min(
            base_score + evidence_bonus + interface_bonus,
            100
        )

        level = get_risk_level(score)

        category_scores[pattern] = {
            "score": score,
            "level": level,
            "count": evidence_count
        }

        for item in findings:

            analyzed_results.append({
                **item,
                "score": score,
                "level": level
            })

    high = sum(
        item["level"] == "High"
        for item in category_scores.values()
    )

    medium = sum(
        item["level"] == "Medium"
        for item in category_scores.values()
    )

    low = sum(
        item["level"] == "Low"
        for item in category_scores.values()
    )

    overall_score = max(
        (item["score"] for item in category_scores.values()),
        default=0
    )

    if not analyzed_results:
        overall_risk = "NO INDICATORS DETECTED"

    else:
        overall_risk = get_risk_level(
            overall_score
        ).upper()

    return {
        "total": len(analyzed_results),
        "high": high,
        "medium": medium,
        "low": low,
        "overall_score": overall_score,
        "overall_risk": overall_risk,
        "category_scores": category_scores,
        "results": analyzed_results
    }
