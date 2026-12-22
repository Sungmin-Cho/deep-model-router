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
    assert set(listed.group(1).replace(",", " ").split()) == set(CFG["effort_map"]["claude"].values())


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
def test_a_failure_of_the_old_id_retries_where_a_failure_of_the_live_one_does(key, runtime):
    """A control loop that crosses the release holding a failure of the old id
    gets the retry the live id gets: the history row keeps the tier, and tier 2
    has something strictly stronger to go to."""
    _new, old = _ids(key)
    kw = dict(task_class="IMPLEMENTATION", complexity=2, uncertainty=1, blast_radius=1, reversibility=1,
              runtime=runtime, prior_failures=1)
    was = route(Task(**kw, prior_models=[old]), CFG)
    now = route(Task(**kw, prior_models=[CFG["models"][key]["id"]]), CFG)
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
