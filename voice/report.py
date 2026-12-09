"""The body of GET /api/voice/report, worked out from logs/voice.jsonl, never typed by hand.

Add it to your FRIDAY server (FastAPI) in two lines, and deploy the server with the committed log:

    from voice.report import report_from_file

    @app.get("/api/voice/report")
    def voice_report():
        return report_from_file("logs/voice.jsonl")
"""
import math

from voice.log import read_turns


def nearest_rank(values, p):
    """The nearest-rank percentile of values: p is 0.5 for the median and 0.95 for the slow end."""
    # TODO 6 (s6-w23-d1, recall "slow-turn": report the slow end, not just the average; the nearest rank is
    #   week 21's frozen-morning lab): sort the values, then take the item at place math.ceil(len(values) * p) - 1.
    #   With 20 turns the median is the 10th smallest (place 9) and p95 the 19th (place 18). No values: None.
    if not values:
        return None
    return sorted(values)[math.ceil(len(values) * p) - 1]


def report(turns, budget_ms=800):
    """{"turns", "median_ms", "p95_ms", "budget_ms", "barge_ins"} for a list of logged turns."""
    # TODO 7 (s6-w23-d1, recall "slow-turn", and the contract on the project page): totals is every
    #   turn's total_ms. Return a dict with "turns": the turns as they are,
    #   "median_ms": nearest_rank(totals, 0.5), "p95_ms": nearest_rank(totals, 0.95), "budget_ms": budget_ms,
    #   and "barge_ins": [{"n": ..., "stop_ms": ...}] for every turn that has a stop_ms.
    totals = [turn["total_ms"] for turn in turns]
    return {
        "turns": turns,
        "median_ms": nearest_rank(totals, 0.5),
        "p95_ms": nearest_rank(totals, 0.95),
        "budget_ms": budget_ms,
        "barge_ins": [
            {"n": turn["n"], "stop_ms": turn["stop_ms"]}
            for turn in turns
            if "stop_ms" in turn
        ],
    }


def report_from_file(path="logs/voice.jsonl", budget_ms=800):
    return report(read_turns(path), budget_ms)
