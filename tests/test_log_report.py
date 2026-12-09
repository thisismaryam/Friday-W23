"""The voice log and the report the checker reads: every number worked out from logs/voice.jsonl."""
from voice.log import HELPERS, append_turn, read_turns, turn_line
from voice.report import nearest_rank, report, report_from_file

TIMES = {"done_ms": 300.4, "stt_ms": 118.6, "first_token_ms": 240, "first_audio_ms": 95.2, "network_ms": 0}


def test_a_turn_line_adds_up():
    line = turn_line(7, TIMES)
    want = {"n": 7, "done_ms": 300, "stt_ms": 119, "first_token_ms": 240, "first_audio_ms": 95, "network_ms": 0, "total_ms": 754}
    assert line == want, f"TODO 5 in voice/log.py: each helper rounded to whole ms, and total_ms their sum. Expected {want}, got {line}."


def test_a_barge_in_is_on_its_line():
    line = turn_line(8, TIMES, stop_ms=180.3)
    assert line.get("stop_ms") == 180, f"TODO 5 in voice/log.py: a turn that was interrupted keeps its stop_ms. Got {line}."


def test_one_json_line_per_turn(tmp_path):
    log = tmp_path / "logs" / "voice.jsonl"
    append_turn(str(log), turn_line(1, TIMES))
    append_turn(str(log), turn_line(2, TIMES))
    assert log.read_text().count("\n") == 2 and [t["n"] for t in read_turns(str(log))] == [1, 2]


def test_log_and_report_normalize_network_total_and_barge_ins(tmp_path):
    path = tmp_path / "voice.jsonl"
    first = {
        "n": 1,
        "done_ms": 100,
        "stt_ms": 200,
        "first_token_ms": 300,
        "first_audio_ms": 150,
        "total_ms": 1,
        "stop_ms": 225,
        "unrelated": "discarded",
    }
    second = {
        "n": 2,
        "done_ms": 150,
        "stt_ms": 100,
        "first_token_ms": 100,
        "first_audio_ms": 100,
        "network_ms": 25,
        "total_ms": 999,
    }
    append_turn(str(path), first)
    append_turn(str(path), second)

    required = {"n", *HELPERS, "total_ms"}
    lines = read_turns(str(path))
    result = report(lines)

    assert lines[0]["network_ms"] == 0
    assert lines[0]["total_ms"] == sum(lines[0][name] for name in HELPERS)
    assert set(lines[0]) == required | {"stop_ms"}
    assert lines[1]["total_ms"] == sum(lines[1][name] for name in HELPERS)
    assert set(lines[1]) == required
    assert result["turns"] == lines
    assert result["barge_ins"] == [{"n": 1, "stop_ms": 225}]


def test_the_slow_end_by_nearest_rank():
    totals = list(range(600, 1000, 20))                # 20 turns: 600, 620, ..., 980
    assert nearest_rank(totals, 0.5) == 780, f"TODO 6 in voice/report.py: the median of 20 turns is the 10th smallest, 780. Got {nearest_rank(totals, 0.5)}."
    assert nearest_rank(totals, 0.95) == 960, f"TODO 6: p95 of 20 turns is the 19th smallest, 960. Got {nearest_rank(totals, 0.95)}."
    assert nearest_rank([900, 700, 800], 0.5) == 800, "TODO 6: sort the values first."


def test_the_report_matches_the_contract(tmp_path):
    log = tmp_path / "voice.jsonl"
    for n in range(1, 21):
        times = dict(TIMES, done_ms=200 + n * 10)
        append_turn(str(log), turn_line(n, times, stop_ms=150 if n in (4, 9) else None))
    r = report_from_file(str(log))
    turns = r.get("turns", [])
    totals = sorted(t.get("total_ms", 0) for t in turns)
    assert len(turns) == 20, f"TODO 7 in voice/report.py: the report lists every turn in the log. Got {len(turns)}."
    assert r.get("median_ms") == totals[9] and r.get("p95_ms") == totals[18], f"TODOs 6 and 7: median_ms and p95_ms come from the turns' total_ms by nearest rank. Got {r.get('median_ms')} and {r.get('p95_ms')}."
    assert r.get("budget_ms") == 800, "TODO 7: budget_ms is your budget, 800."
    assert r.get("barge_ins") == [{"n": 4, "stop_ms": 150}, {"n": 9, "stop_ms": 150}], f"TODO 7: barge_ins lists every turn with a stop_ms. Got {r.get('barge_ins')}."
    assert report([]).get("median_ms") is None, "TODO 6: no turns yet means no median: None."
