"""The Claude senior and balanced seats' generation bump (design 2026-12-22, the
Opus and Sonnet generations released 2026-12-21).

Both ids went through the automatic path: the installed Claude Code's catalog
carries them, model_sync's P0-P4 gates passed, the overlay published them and
`model_sync.py promote` wrote them into the registry. These tests pin what
promote does not write and what the bump must leave behind: every effort token
of the family map probed on both ids, the documented prices, the conditions of
use the provider's documentation states, the substitution caveat with a ledger
row for this generation, the old ids as history input that no route seats, and
ledger rows that say what was probed and what was only read.

The ids are read from the succession fixture by their place in each line, so
that a later bump of either seat leaves these tests about this one.

Run:  python3 -m pytest skills/model-router/tests/test_claude_opus_sonnet_bump.py -q
"""

import copy
import json
import re
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

from route_task import Task, load_config, route  # noqa: E402

CFG = load_config()
FIXTURE = json.loads((SKILL / "tests" / "fixtures" / "id-succession.json").read_text())
CHAINS = FIXTURE["chains"]
LEDGER = {e["item"]: e for e in CFG["verification_ledger"]["entries"]}
KEYS = ("claude_senior", "claude_worker_balanced")
AT = {"claude_senior": 2, "claude_worker_balanced": 2}     # this bump: each line's third id from its second
# input, output, cached_input, cache_write (5-minute) per MTok as the pricing page states them
RATES = {"claude_senior": (4.0, 20.0, 0.2, 5.0), "claude_worker_balanced": (2.0, 10.0, 0.1, 2.5)}
WAS_CACHED = {"claude_senior": 0.2, "claude_worker_balanced": 0.2}
WAS_VERIFIED = {"claude_senior": "2026-09-25", "claude_worker_balanced": "2026-09-30"}
TIER = 2
PROBED = {"low", "medium", "high", "xhigh", "max"}          # the tokens the family map emitted at this bump
CLI, NEEDS_CLI, DAY = "2.1.355", "2.1.354", "2026-12-22"
SUBSTITUTION = "Opus 5.6 and Sonnet 5.6 provider-side model substitution (refusal classifier)"


def _ids(key: str) -> tuple[str, str]:
    return CHAINS[key][AT[key]], CHAINS[key][AT[key] - 1]


def _row(key: str) -> dict:
    """The row that holds this bump's id: the seat while the id is live, its
    history row after a later bump."""
    new, _old = _ids(key)
    live = CFG["models"][key]
    return live if live["id"] == new else CFG["models"][f"{key}@{new}"]


def _text(item: str) -> str:
    return " ".join(LEDGER[item]["evidence"].split())


@pytest.mark.parametrize("key", KEYS)
def test_the_row_is_the_probed_generation_with_no_effort_exception(key):
    """Every token the claude family map emits was accepted on both ids, so
    neither row carries a map or a ceiling. The tier is the one each row had: a
    generation bump moves no tier by itself."""
    new, _old = _ids(key)
    row = _row(key)
    assert row["id"] == new and row["capability_tier"] == TIER
    for leaf in ("effort_map", "effort_ceiling", "context_window"):
        assert leaf not in row, leaf
    item = f"{new} reasoning-effort values"
    assert LEDGER[item]["status"] == "verified" and LEDGER[item]["probed_on"] == DAY
    listed = re.search(r"SUCCEEDED with pong and served by the requested id: ([a-z, ]+) \(attempts", _text(item))
    assert listed, _text(item)
    assert set(listed.group(1).replace(",", " ").split()) == PROBED
    if CFG["models"][key]["id"] == new:                    # while the seat is live, all it can be sent was probed
        assert set(CFG["effort_map"]["claude"].values()) <= PROBED


@pytest.mark.parametrize("key", KEYS)
def test_the_prices_are_the_documented_rates_with_no_long_context_tier(key):
    new, _old = _ids(key)
    price = _row(key)["price_per_mtok"]
    assert (price["input"], price["output"], price["cached_input"], price["cache_write"]) == RATES[key]
    assert price["verified_on"] == DAY and "long_context" not in price
    doc = LEDGER[f"{new} pricing and context window"]
    assert doc["status"] == "documented" and doc["source"] == price["source"] and doc["probed_on"] == DAY
    assert "no long-context tier" in _text(f"{new} pricing and context window")


@pytest.mark.parametrize("key", KEYS)
def test_the_conditions_of_use_are_recorded_and_said_to_be_read_not_probed(key):
    """The version floor holds for both ids; the retention requirement and the
    Enterprise permission were found for the Opus alone, and its row says that
    none of the three was probed."""
    new, _old = _ids(key)
    text = _text(f"{new} pricing and context window")
    assert f"Claude Code {NEEDS_CLI} or later" in text
    retention = "30-day data retention requirement" in text
    assert retention == (key == "claude_senior")
    if retention:
        assert "none of them probed here" in text and "unavailable_models" in text
        assert "on an Enterprise plan, the organization's own permission for the model" in text
    else:
        assert "Enterprise" not in text


@pytest.mark.parametrize("key", KEYS)
def test_the_old_id_is_a_history_row_with_its_own_prices(key):
    new, old = _ids(key)
    hist = CFG["models"][f"{key}@{old}"]
    assert hist["id"] == old and hist["history_of"] == key
    assert hist["dispatchable"] is False and "lineage" not in hist
    assert hist["capability_tier"] == TIER
    price = hist["price_per_mtok"]
    assert price["verified_on"] == WAS_VERIFIED[key]
    assert price["cached_input"] == WAS_CACHED[key]        # moved with the row, not re-read into it
    assert FIXTURE["prior_failure_exit"][f"{key}@{old}"] == 0
    # a line keeps every id it held
    assert CFG["models"][f"{key}@{CHAINS[key][0]}"]["history_of"] == key


def _emitted(r):
    rv = r.get("review") or {}
    return {r.get("selected_model"), rv.get("judge_model"), *(rv.get("reviewer_models") or ())}


@pytest.mark.parametrize("key", KEYS)
def test_no_earlier_id_of_either_line_is_ever_seated(key):
    """Wherever the seat is reached - including with the live id itself out -
    no superseded id of the line comes back, as a worker, a reviewer or a
    judge."""
    live = CFG["models"][key]["id"]
    past = {mid for mid in CHAINS[key] if mid != live}
    assert _ids(key)[1] in past
    m = CFG["models"]
    scenarios = ({}, {"unavailable_models": [live]},
                 {"unavailable_models": [m["claude_architect"]["id"]]},
                 {"unavailable_models": [m["xai_frontier"]["id"]]},
                 {"_family_quota": {"openai": "exhausted"}},
                 {"_local_policy": {"allowed_families": ["claude"]}})
    seen_live = False
    for runtime in sorted(CFG["runtimes"]):
        for cls in CFG["worker_selection"]:
            for dims in ((1, 1, 1, 0), (2, 2, 2, 1), (3, 3, 3, 3)):
                for flags in ([], ["review_disagreement"]):
                    for extra in scenarios:
                        out = route(Task(task_class=cls, complexity=dims[0], uncertainty=dims[1],
                                         blast_radius=dims[2], reversibility=dims[3], runtime=runtime,
                                         flags=list(flags), **copy.deepcopy(extra)), CFG)
                        assert not past & _emitted(out), (runtime, cls, dims, flags, extra)
                        seen_live = seen_live or live in _emitted(out)
    assert seen_live        # the sweep does reach the seat it is about


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("runtime", ["claude_code", "codex"])
def test_a_failure_of_the_old_id_retries_where_a_failure_of_this_one_does(key, runtime):
    """A control loop that crosses the release holding a failure of the old id
    gets the retry this bump's id gets, live or later itself history: the history row
    keeps the tier, and tier 2 has something strictly stronger to go to."""
    new, old = _ids(key)
    kw = dict(task_class="IMPLEMENTATION", complexity=2, uncertainty=1, blast_radius=1, reversibility=1,
              runtime=runtime, prior_failures=1)
    was = route(Task(**kw, prior_models=[old]), CFG)
    now = route(Task(**kw, prior_models=[new]), CFG)
    assert was["terminal"] is None and now["terminal"] is None
    assert was["selected_model"] == now["selected_model"]
    tier = {m["id"]: m["capability_tier"] for m in CFG["models"].values()}
    assert tier[was["selected_model"]] > TIER


@pytest.mark.parametrize("key", KEYS)
def test_the_old_id_is_accepted_as_unavailable_input_and_changes_nothing(key):
    """A host that still lists the old id as unavailable gets the route it
    would get without the entry."""
    _new, old = _ids(key)
    for cls in ("IMPLEMENTATION", "REVIEW", "ARCHITECTURE"):
        kw = dict(task_class=cls, complexity=2, uncertainty=2, blast_radius=2, reversibility=1,
                  runtime="claude_code")
        plain, withheld = route(Task(**kw), CFG), route(Task(**kw, unavailable_models=[old]), CFG)
        assert plain["selected_model"] == withheld["selected_model"], cls
        assert (plain.get("review") or {}).get("reviewer_models") == \
            (withheld.get("review") or {}).get("reviewer_models"), cls


@pytest.mark.parametrize("key", KEYS)
def test_the_model_id_row_says_the_first_attempt_was_withheld_and_why(key):
    """The scheduled tick's probe of the same morning failed on a Claude Code
    older than the documented floor; the row that records the pass says so."""
    new, old = _ids(key)
    row = LEDGER[f"{new} model id"]
    assert row["status"] == "verified" and row["cli_version"] == CLI and row["probed_on"] == DAY
    text = _text(f"{new} model id")
    assert f"{old} -> {new}" in text and "P1" in text and "P3" in text and "P4 accepted max" in text
    assert "withheld it" in text and "2.1.348" in text and NEEDS_CLI in text
    argv = row["argv"].split()
    assert argv[argv.index("--model") + 1] == new and argv[argv.index("--permission-mode") + 1] == "plan"


@pytest.mark.parametrize("key", KEYS)
def test_the_maker_seat_row_is_an_attended_probe_answered_by_a_script(key):
    new, _old = _ids(key)
    row = LEDGER[f"{new} maker seat"]
    assert row["status"] == "verified"
    argv = row["argv"].split()
    assert argv[argv.index("--model") + 1] == new and "acceptEdits" in argv
    assert re.fullmatch(r"m\d{8}T\d{6}-[0-9a-f]{8}-1", row["attempt_id"])
    text = _text(f"{new} maker seat")
    assert f"with --model {new}" in text and "after UTF-8 decoding and trimming" in text
    assert "ended SUCCEEDED" in text and re.search(r"Receipt sha256 [0-9a-f]{64}\b", text)
    assert "answered by an expect script with the user's permission" in text


@pytest.mark.parametrize("key", KEYS)
def test_the_substitution_caveat_is_carried_and_documented_for_this_generation(key):
    """The refusal classifiers stay, and this generation's documentation says
    what Claude Code does with a declined request. The caveat on the row and a
    documented ledger row naming the generation's own fallbacks go together."""
    new, old = _ids(key)
    assert LEDGER[SUBSTITUTION]["status"] == "documented"
    text = _text(SUBSTITUTION)
    assert "not an execution probe" in text and "was not provoked or observed" in text
    assert new in text and old in text and "None of the targets is a live row" in text
    if CFG["models"][key]["id"] == new:
        assert CFG["models"][key]["served_model_caveats"] == ["security_sensitive"]
        out = route(Task(task_class="IMPLEMENTATION", complexity=2, uncertainty=1, blast_radius=1,
                         reversibility=1, runtime="claude_code", flags=["security_sensitive"],
                         unavailable_models=[m["id"] for k, m in CFG["models"].items()
                                             if "history_of" not in m and k != key
                                             and m.get("capability_tier") != 3]), CFG)
        assert new in _emitted(out), out["terminal"]
        assert any(f"{key} is declared_only" in n for n in out["notes"])


@pytest.mark.parametrize("key", KEYS)
def test_the_vendor_table_is_recorded_as_read_and_is_not_a_tier_input(key):
    """The only external figures found on the bump's day are the vendor's own. The
    row says so, draws no ranking from them, and says they move nothing."""
    new, _old = _ids(key)
    item = f"{new} tier evidence (external)"
    assert LEDGER[item]["status"] == "documented" and LEDGER[item]["source"].startswith("https://www.anthropic.com/")
    text = _text(item)
    assert "summarizing reader" in text and "not measurements of this router" in text
    assert "the only source found" in text and "ahead of" not in text
    assert "never the reason a tier moves" in text


def test_the_balanced_rows_comment_does_not_credit_the_new_id_with_the_old_ones_scores():
    """The tier's two October replays measured the id the key held then. The
    comment above the live row names it (design review d1)."""
    if CFG["models"]["claude_worker_balanced"]["id"] != _ids("claude_worker_balanced")[0]:
        pytest.skip("a later bump rewrote the row's comment")
    raw = (SKILL / "config" / "model-routing.yaml").read_text()
    head = raw[:raw.index("\n  claude_worker_balanced:\n")]
    comment = " ".join(head[head.rindex("\n\n"):].replace("#", " ").split())
    assert f"both put {_ids('claude_worker_balanced')[1]}, the id this key held then" in comment
    assert "those scores are not its own" in comment and "this model level" not in comment


# --------------------------------------------------------------------------- the two replays

from test_claude_architect_bump import _sentences, _tier_claims  # noqa: E402

REPO = SKILL.parent.parent
PUBLISHED_IN = "1.27.2"
RUN_DAY = "2026-12-23"
MARGIN, SEPARATION = 0.05, 0.10
KINDS = ("review", "implementation")
SCORED = re.compile(r"([a-z0-9][a-z0-9.\-]*) (0\.\d{6})\b")
JUDGE = CHAINS["openai_frontier"][0]                 # the judge outside the subjects' family
# The anchors by their place in each line, as the 1.27.1 registry held them.
ANCHOR = {"architect": CHAINS["claude_architect"][2], "frontier": CHAINS["openai_frontier"][2],
          "sol": CHAINS["openai_reasoning"][3], "terra": CHAINS["openai_worker_balanced"][1],
          "neon": CFG["models"]["gemini_neon"]["id"], "claude_senior": CHAINS["claude_senior"][1],
          "claude_worker_balanced": CHAINS["claude_worker_balanced"][1]}
OTHER = {"claude_senior": "claude_worker_balanced", "claude_worker_balanced": "claude_senior"}
# where the ledger first recorded each anchor's score, or repeated it before this bump
HELD_IN = {"architect": "claude_architect {} replay (2026-11-10)", "frontier": "openai_frontier {} replay (2026-12-14)"}
NAME = {"claude_senior": "Claude Opus 5.6", "claude_worker_balanced": "Claude Sonnet 5.6"}


def _item(key: str, kind: str) -> str:
    return f"{key} {kind} replay ({RUN_DAY})"


def _scores(text: str) -> dict:
    """`<registry id> <score>` pairs as a row records them (six places), first mention each."""
    ids = {m["id"] for m in CFG["models"].values()} | set(ANCHOR.values())
    out = {}
    for mid, value in SCORED.findall(text):
        if mid in ids:
            out.setdefault(mid, float(value))
    return out


def _num(rx: str, text: str) -> float:
    found = re.search(rx, text)
    assert found, rx
    return float(found.group(1))


def _tier2(key: str, kind: str, s: dict) -> list:
    """The other live tier-2 rows; the read-only gemini row counts on the review replay only."""
    return [s[ANCHOR[OTHER[key]]], s[ANCHOR["sol"]]] + ([s[ANCHOR["neon"]]] if kind == "review" else [])


def _bar(key: str, kind: str) -> float:
    return min(_tier2(key, kind, _scores(_text(_item(key, kind))))) - MARGIN


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("key", KEYS)
def test_a_replay_row_rederives_its_verdict_and_its_advisory(key, kind):
    """Hold by the gate (tier-3 mean over the lowest other tier-2 row), whatever the subject
    scores; then the advisory: not below the lowest other tier-2 row less the margin."""
    new, old = _ids(key)
    row, text = LEDGER[_item(key, kind)], _text(_item(key, kind))
    assert row["status"] == "verified" and row["probed_on"] == RUN_DAY
    assert re.search(r"summary\.json sha256 [0-9a-f]{64}[);]", text)
    s = _scores(text)
    tier2, tier3 = _tier2(key, kind, s), (s[ANCHOR["architect"]] + s[ANCHOR["frontier"]]) / 2
    # the method's gate fails, and the row says it was known beforehand and measures nothing
    assert abs(_num(r"tier-3 mean (0\.\d{6})", text) - tier3) < 2e-6
    gate = _num(r"lowest other tier-2 row, is (0\.\d{6}) where 0\.10 is needed", text)
    assert abs(gate - (tier3 - min(tier2))) < 2e-6 and gate < SEPARATION
    assert "verdict is hold, and was before any dispatch" in text
    assert "capability_tier 2 holds by that gate; this replay does not measure it" in text
    # the advisory
    assert abs(_num(r"\(mean (0\.\d{6})\)", text) - sum(tier2) / len(tier2)) < 2e-6
    a_gate = _num(r"\(gate (0\.\d{6}), met\)", text)
    assert abs(a_gate - (sum(tier2) / len(tier2) - s[ANCHOR["terra"]])) < 2e-6 and a_gate >= SEPARATION
    bar = _num(r"met\); bar (0\.\d{6})", text)
    assert abs(bar - (min(tier2) - MARGIN)) < 2e-6 and s[new] >= bar
    assert re.search(rf"{re.escape(new)} {s[new]:.6f} \([^)]*\): not below tier 2", text)
    assert "traddle" in text
    # the previous id: beside, with the value earlier rows hold, and never an anchor
    was = _num(rf"previous id, {re.escape(old)}, scored (0\.\d{{6}})", text)
    assert was == _scores(_text(HELD_IN["architect"].format(kind)))[old]
    assert old not in s and "never an anchor" in text and "nothing is read from" in text


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("key", KEYS)
def test_the_anchors_are_the_scores_earlier_rows_published(key, kind):
    s = _scores(_text(_item(key, kind)))
    earlier = _scores(_text(HELD_IN["frontier"].format(kind)))
    for name in ("frontier", "sol", "terra", "neon", OTHER[key]):
        assert s[ANCHOR[name]] == earlier[ANCHOR[name]], name
    assert s[ANCHOR["architect"]] == _scores(_text(HELD_IN["architect"].format(kind)))[ANCHOR["architect"]]


@pytest.mark.parametrize("key", KEYS)
def test_the_review_score_is_the_mean_of_the_packages(key):
    new, _old = _ids(key)
    text = _text(_item(key, "review"))
    s = _scores(text)[new]
    packages = [float(v) for v in re.search(rf"{re.escape(new)} {s:.6f} \(packages ([^)]*)\)", text).group(1).split(", ")]
    assert len(packages) == 3 and abs(sum(packages) / 3 - s) < 2e-6


def test_the_implementation_scores_are_whole_runs_and_their_distance_is_stated():
    for key, (word, runs) in {"claude_senior": ("ten", 10), "claude_worker_balanced": ("eleven", 11)}.items():
        text, s = _text(_item(key, "implementation")), _scores(_text(_item(key, "implementation")))
        assert s[_ids(key)[0]] == runs / 16 and f"({word} of sixteen runs" in text
        assert "not below tier 2; nine runs would be" in text and runs / 16 >= _bar(key, "implementation")
        assert max(n for n in range(17) if n / 16 < _bar(key, "implementation")) == 9
    # ten runs clear the bar by less than one whole run: said as what nine would do (review i2)
    assert "ten of sixteen runs, and nine would be below its bar" in _changelog("CHANGELOG.md")
    assert "16회 중 10회이고, 9회였다면 기준 아래" in _changelog("CHANGELOG.ko.md")
    assert "ten of sixteen runs, and nine would be below the bar" in _section()


def test_the_sonnet_review_margin_and_the_readings_below_are_published():
    """Its primary clears the bar by less than one item, and three sensitivities that decide
    nothing read below: the ledger and every published text say both."""
    key = "claude_worker_balanced"
    new, _old = _ids(key)
    text = _text(_item(key, "review"))
    s = _scores(text)
    margin = _num(r"not below tier 2, by (0\.\d{6}), which is less than one item", text)
    assert abs(margin - (s[new] - _bar(key, "review"))) < 2e-6
    assert margin < min(1 / 11, 1 / 9) / 6                     # one item, one review of two, one package of three
    bars = [_num(rx, text) for rx in (r"tier-2 row \(bar (0\.\d{6})\)", re.escape(ANCHOR["neon"]) + r" alone \(bar (0\.\d{6})\)",
                                      re.escape(ANCHOR["sol"]) + r" as graded \(bar (0\.\d{6})\)")]
    assert abs(bars[0] - (s[ANCHOR["claude_senior"]] - MARGIN)) < 2e-6
    assert abs(bars[1] - (s[ANCHOR["neon"]] - MARGIN)) < 2e-6
    sol = _text("openai_reasoning review replay (2026-11-18)")
    assert abs(bars[2] - (_num(r"correction below, (0\.\d{6})", sol) - MARGIN)) < 2e-6
    with_it = _num(r"in the rep's place the recall is (0\.\d{6})", text)
    assert all(with_it >= b for b in bars) and "above the bars of the three readings named above, too" in text
    assert all(s[new] < b for b in bars) and "deciding nothing, three readings say below tier 2" in text
    assert "less than one finding" in _changelog("CHANGELOG.md") and "three readings" in _changelog("CHANGELOG.md")
    assert "지적 하나가 안 되는 차이" in _changelog("CHANGELOG.ko.md") and "판독 중 셋은" in _changelog("CHANGELOG.ko.md")
    assert "less than one finding of one review. Three readings" in _section()
    # it is below the weakest other row and clears only the margin: said wherever the question is
    weakest = min(_tier2(key, "review", s))
    assert weakest == s[ANCHOR["sol"]]
    assert _bar(key, "review") <= s[new] < weakest
    assert f"below GPT-6.2 Sol's {_pct(weakest)}%, the weakest of the others" in _changelog("CHANGELOG.md")
    assert f"가장 약한 GPT-6.2 Sol의 {_pct(weakest)}%보다 낮고" in _changelog("CHANGELOG.ko.md")
    assert f"below the weakest other tier-2 row's {_pct(weakest)}%" in _section()
    assert f"below that row's {weakest:.6f}, within the margin" in _text(f"{key} quality evidence after the {new} id bump")


def test_the_open_question_names_the_margin_wherever_it_is_asked():
    """"Below the weakest other tier-2 row" without the margin is false for one of the four
    readings (review i1, both reviewers)."""
    for key in KEYS:
        text = _text(f"{key} quality evidence after the {_ids(key)[0]} id bump")
        assert "falls below the weakest other tier-2 row by more than the margin of 0.05" in text
    assert "falls more than five points below the weakest other tier-2 model" in _changelog("CHANGELOG.md")
    assert "가장 약한 다른 tier-2 모델보다 5%p 넘게 아래인가" in _changelog("CHANGELOG.ko.md")
    assert "fall below the weakest other tier-2 row by more than the margin?" in _section()


def test_the_review_that_was_run_again_is_disclosed_with_the_value_it_would_give():
    key = "claude_worker_balanced"
    text = _text(_item(key, "review"))
    with_it = _num(r"in the rep's place the recall is (0\.\d{6})", text)
    a, b, c = (float(v) for v in re.search(r"\(packages ([^)]*)\)", text).group(1).split(", "))
    b_then = _num(r"\(package B (0\.\d{6})\)", text)
    assert abs(b_then - (b + (6 - 3) / 9 / 2)) < 2e-6          # six items in place of three, in one review of two
    assert abs(with_it - (a + b_then + c) / 3) < 2e-6 and with_it > _scores(text)[_ids(key)[0]]
    assert "noticed after the scores were known" in text and "discarded and the judge run once more" in text
    pct = _pct(with_it)
    for where, words in {"CHANGELOG.md": f"raise the model's review figure to {pct}%",
                         "CHANGELOG.ko.md": f"이 모델의 리뷰 수치는 {pct}%"}.items():
        assert words in _changelog(where), where
    assert f"With it in place the model recalls {pct}%" in _section()


@pytest.mark.parametrize("key", KEYS)
def test_the_tier_did_not_move_and_the_quality_row_says_why(key):
    new, old = _ids(key)
    assert _row(key)["capability_tier"] == TIER
    row = LEDGER[f"{key} quality evidence after the {new} id bump"]
    text = " ".join(row["evidence"].split())
    for kind in KINDS:
        assert _item(key, kind) in text
        assert f"{_scores(_text(_item(key, kind)))[new]:.6f}" in text
    assert "not a measured tier" in text and "hold by its gate before the first dispatch" in text
    assert f"{key} quality evidence after the {old} id bump" in row["supersedes"]


def _changelog(name: str) -> str:
    text = (REPO / name).read_text()
    start = text.index(f"## [{PUBLISHED_IN}]")
    return text[start:text.index("\n## [", start + 1)]


def _profile() -> str:
    return (SKILL / "references" / "model-profiles.md").read_text()


def _raw_section() -> str:
    text = _profile()
    a = text.index(f"## The Claude senior and balanced seats' replays on {RUN_DAY}")
    end = text.find("\n## ", a + 1)
    return text[a:end if end != -1 else len(text)]


def _section() -> str:
    return " ".join(_raw_section().split())


def _published() -> dict:
    out = {"profile": _raw_section(), "CHANGELOG.md": _changelog("CHANGELOG.md"),
           "CHANGELOG.ko.md": _changelog("CHANGELOG.ko.md")}
    return out | {_item(k, kind): _text(_item(k, kind)) for k in KEYS for kind in KINDS}


CLAIM = re.compile(r"\b(?:confirm\w*|support\w*|validat\w*|prov(?:e|es|ed|en)|measured? (?:at|as|to be)"
                   r"|tier[ -]2 (?:was|is|has been) measured)\b|입증|뒷받침|확인(?:됐|되었|했)|측정된 tier", re.I)


def _tier2_claims(text: str) -> list:
    """Sentences naming tier 2 (a Korean particle may follow the numeral) with a claim word."""
    return [x for x in _sentences(text) if re.search(r"\btier[ -]2(?!\d)", x, re.I) and CLAIM.search(x)]


def test_nothing_published_says_a_tier_was_measured_or_supported():
    """Tier 2 is what the gate left in place. A tripwire for a claim word next to it."""
    for form in ("Tier 2 was measured on both.", "tier 2가 확인됐다.", "The replays confirm tier 2.", "두 재현이 tier 2를 뒷받침한다."):
        assert _tier2_claims(form), form
    assert not _tier2_claims("Tier 2 holds by the gate. Two of the tier-20 rows were confirmed.")
    for where, text in _published().items():
        assert not _tier_claims(text), (where, _tier_claims(text))
        assert not _tier2_claims(text), (where, _tier2_claims(text))


def test_nothing_published_ranks_the_generations_or_the_two_subjects():
    """The plan forbade reading a new id against its previous one, or the two new ids against
    each other. A tripwire for ranking words next to a subject's name, not a proof."""
    names = r"(?:Opus|Sonnet) 5\.6|claude-(?:opus|sonnet)-5-6|previous (?:model|generation|id)|predecessor|전 세대|이전 세대"
    words = (r"\b(?:better|worse|improv\w*|regress(?:ed|es)?|declin\w*|outperform\w*|stronger|weaker than)\b"
             r"|더 낫|더 나쁘|향상|하락|후퇴|개선")
    for where, text in _published().items():
        for sentence in _sentences(text):
            if re.search(names, sentence) and re.search(words, sentence, re.I):
                assert re.search(r"forbade|ruled out|not read|nothing is read", sentence), (where, sentence)


def _pct(value: float) -> int:
    return int(100 * value + 0.5)                              # half up


def test_the_published_percentages_are_the_ledgers_scores():
    s = {(k, kind): _scores(_text(_item(k, kind))) for k in KEYS for kind in KINDS}
    own = {(k, kind): _pct(s[k, kind][_ids(k)[0]]) for k in KEYS for kind in KINDS}
    bar = {(k, kind): round(100 * _bar(k, kind), 1) for k in KEYS for kind in KINDS}
    was = {(k, kind): _pct(_num(rf"previous id, {re.escape(_ids(k)[1])}, scored (0\.\d{{6}})", _text(_item(k, kind))))
           for k in KEYS for kind in KINDS}
    O, S = KEYS
    alone = [_pct(_num(r"family \((0\.\d{6})\)", _text(_item(O, "review")))),
             _pct(_num(re.escape(JUDGE) + r" alone gives (0\.\d{6})", _text(_item(S, "review"))))]
    graded = [_pct(_num(r"as graded \((0\.\d{6})\)", _text(_item(O, "review")))),
              _pct(_num(r"As graded it is (0\.\d{6})", _text(_item(S, "review"))))]
    assert (own[O, "review"], own[S, "review"], own[O, "implementation"], own[S, "implementation"]) == (48, 45, 63, 69)
    assert alone == [48, 45] and graded == [48, 48]
    at = lambda who, kind: _pct(s[O, kind][ANCHOR[who]])            # noqa: E731
    readings = [own[O, "review"], bar[O, "review"], own[S, "review"], bar[S, "review"],
                bar[O, "implementation"], own[O, "implementation"], own[S, "implementation"]]
    assert bar[O, "implementation"] == bar[S, "implementation"]
    want = [[own[O, "review"], own[S, "review"], at("architect", "review"), at("neon", "review"),
             at("frontier", "review"), at("sol", "review")],
            [own[O, "implementation"], own[S, "implementation"], at("architect", "implementation"),
             at("frontier", "implementation")],
            readings,
            [was[O, "review"], was[O, "implementation"], was[S, "review"], was[S, "implementation"]],
            alone]
    assert at("frontier", "implementation") == at("sol", "implementation")      # the pair the text joins
    num = r"(\d+(?:\.\d+)?)%"
    en = [rf"Opus 5\.6 recalls {num} and Claude Sonnet 5\.6 {num} \(Claude Fable 5\.2 {num}, Gemini 4 Neon {num}, "
          rf"GPT-6\.3 Astra {num}, GPT-6\.2 Sol {num}\)",
          rf"passes {num} of its runs and Claude Sonnet 5\.6 {num} \(Claude Fable 5\.2 {num}, GPT-6\.3 Astra and GPT-6\.2 Sol {num}\)",
          None,
          rf"Claude Opus 5\.5 scored {num} and {num} on the same replays in October and Claude Sonnet 5\.5 {num} and {num}",
          rf"the other judge alone gives {num} and {num}"]
    ko = [rf"recall은 Claude Opus 5\.6이 {num}, Claude Sonnet 5\.6이 {num}입니다\(Claude Fable 5\.2 {num}, Gemini 4 Neon {num}, "
          rf"GPT-6\.3 Astra {num}, GPT-6\.2 Sol {num}\)",
          rf"Claude Opus 5\.6 실행의 {num}, Claude Sonnet 5\.6 실행의 {num}가 통과했습니다\(Claude Fable 5\.2 {num}, "
          rf"GPT-6\.3 Astra와 GPT-6\.2 Sol {num}\)",
          None,
          rf"10월에 Claude Opus 5\.5는 {num}와 {num}, Claude Sonnet 5\.5는 {num}와 {num}였습니다",
          rf"다른 심판 단독으로는 {num}와 {num}"]
    for name, patterns in (("CHANGELOG.md", en), ("CHANGELOG.ko.md", ko)):
        text = _changelog(name)
        for rx, numbers in zip(patterns, want):
            if rx:
                m = re.search(rx, text)
                assert m and [float(g) for g in m.groups()] == numbers, (name, rx, m and m.groups())
    m = re.search(rf"\(reviews: {num} against a {num} bar and {num} against {num}; fixes: {num} and {num} against {num}\)",
                  _changelog("CHANGELOG.md"))
    assert [float(g) for g in m.groups()] == readings[:4] + readings[5:] + readings[4:5]
    m = re.search(rf"\(리뷰: 기준 {num} 대비 {num}, 기준 {num} 대비 {num}\. 수정: 기준 {num} 대비 {num}와 {num}\)",
                  _changelog("CHANGELOG.ko.md"))
    assert [float(g) for g in m.groups()] == [readings[n] for n in (1, 0, 3, 2, 4, 5, 6)]
    assert "as graded both are 48%" in _changelog("CHANGELOG.md") and "채점된 그대로는 둘 다 48%" in _changelog("CHANGELOG.ko.md")


def test_the_profiles_table_and_seat_sentence_are_the_ledgers_scores():
    rows = re.findall(r"^\| (Review recall|Implementation pass rate) \| (Claude \w+ 5\.6) \| (.*) \|$", _raw_section(), re.M)
    assert len(rows) == 4
    for label, model, rest in rows:
        key = next(k for k, n in NAME.items() if n == model)
        kind = "review" if label.startswith("Review") else "implementation"
        s = _scores(_text(_item(key, kind)))
        cells = [[float(x) for x in re.findall(r"([\d.]+)%", c)] for c in rest.split(" | ")]
        assert cells == [[_pct(s[_ids(key)[0]])], [_pct(s[ANCHOR["architect"]]), _pct(s[ANCHOR["frontier"]])],
                         sorted((_pct(v) for v in _tier2(key, kind, s)), reverse=True),
                         [_pct(s[ANCHOR["terra"]])], [round(100 * _bar(key, kind), 1)]], (label, model)
    text = _profile()
    a = text.index("### The Claude senior seat")
    seat = " ".join(text[a:text.index("\n### ", a + 1)].split())
    if CFG["models"]["claude_senior"]["id"] != _ids("claude_senior")[0]:
        return                                                  # a later bump rewrote the seat's section
    m = re.search(r"(\d+)% review recall against a ([\d.]+)% bar, and (\d+)% of implementation runs against ([\d.]+)%", seat)
    r, i = (_scores(_text(_item("claude_senior", kind)))[_ids("claude_senior")[0]] for kind in KINDS)
    assert [float(g) for g in m.groups()] == [_pct(r), round(100 * _bar("claude_senior", "review"), 1),
                                              _pct(i), round(100 * _bar("claude_senior", "implementation"), 1)]


def test_what_a_reader_must_know_of_the_measurement_is_in_every_published_text():
    """Who measured, the training overlap and the run that is not counted."""
    want = {"CHANGELOG.md": ("runs on Claude Opus 5.6, one of the two measured models", "training data reaches October 2026",
                             "3 minutes 14 seconds", "19 of the 29"),
            "CHANGELOG.ko.md": ("측정한 두 모델 중 하나인 Claude Opus 5.6", "학습 데이터는 2026년 10월까지", "3분 14초", "29건 중 19건")}
    for name, words in want.items():
        for w in words:
            assert w in _changelog(name), (name, w)
    for w in ("runs on Claude Opus 5.6, one of the two measured models", "training cutoff of October 2026",
              "3 minutes 14 seconds", "Nineteen of the 29"):
        assert w in _section(), w
    ledger = _text(_item("claude_senior", "review")) + _text(_item("claude_senior", "implementation"))
    for w in ("this row's subject", "training data cutoff of October 2026", "3 min 14 s", "19 come from"):
        assert w in ledger, w


def test_the_published_audit_counts_are_the_ledgers():
    """Calls and sessions of both replays, and the two limits of what the readers saw."""
    calls, sessions = 0, 0
    words = {"thirteen": 13, "thirty-two": 32}
    for kind in KINDS:
        text = _text(_item("claude_senior", kind))
        m = re.search(r"every tool call of the ([a-z-]+) sessions of both subjects \(([\d,]+)[,;]", text)
        calls, sessions = calls + int(m.group(2).replace(",", "")), sessions + words[m.group(1)]
    assert (calls, sessions) == (1558, 45)
    assert f"forty-five measured sessions ({calls:,})" in _changelog("CHANGELOG.md")
    assert f"세션 {sessions}개의 도구 호출 {calls:,}건" in _changelog("CHANGELOG.ko.md")
    assert f"{calls:,} calls over forty-five sessions" in _section()
    for where, text in _published().items():
        assert not re.search(r"read answer-bearing|정답이 담긴 자료를 읽", text), where     # four sessions read one line
    assert "the length of the old" in _section() and "given by its length only" in _changelog("CHANGELOG.md")
    assert "길이만 보여" in _changelog("CHANGELOG.ko.md")


def test_what_the_reviews_asked_to_say_stays_said_in_both_languages():
    """Disclosures the implementation reviews (i1, i2) found missing or too strong."""
    pairs = (("names the new id where a caller withholds the seat", "name the new id there", "목록에 새 id를 적으십시오"),
             ("the cached rate the old row recorded", "had recorded $0.20 cached for Claude Sonnet 5.5", "Claude Sonnet 5.5의 캐시 요율을 $0.20으로 기록"),
             ("and that nothing says why it differs", "whether that rate changed or was misread is not known",
              "요율이 바뀐 것인지 전에 잘못 읽은 것인지는 알 수 없습니다"),
             ("the direction of the fixes' bias", "favours the Claude models compared here", "여기서 비교한 Claude 모델들에 유리"),
             ("served_models was not seen to show a switch", "that it shows there is not verified", "거기에 나타나는지는 검증되지 않았습니다"),
             ("the refused review moves three readings", "over the bar in the three that do not", "결정하지 않는 위의 셋은 기준 위로"))
    for what, en, ko in pairs:
        assert en in _changelog("CHANGELOG.md"), what
        assert ko in _changelog("CHANGELOG.ko.md"), what
    assert "would then put it above" in _section() and "favours the Claude rows, both measured models included" in _section()
