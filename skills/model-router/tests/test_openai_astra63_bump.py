"""The OpenAI frontier seat's second generation bump in a row (design
2026-12-14, the Astra generation released 2026-12-11).

The id went through the automatic path with nobody asking: the scheduled tick
of the released router saw it in the account catalog, codex-cli 0.177.4's
bundled catalog carries it, the P0-P4 gates passed, the overlay published it,
and `model_sync.py promote` wrote it into the registry the same day. These
tests pin what promote does not write and what the bump must leave behind: the
documented long-context rates, the per-model effort exception as re-probed on
the new generation, the two catalog effort levels the router never emits, the
old id as history input that no route seats, ledger rows that say what was
probed and what was only read - and that the reasoning seat, whose line has no
newer generation in the same catalog, did not move.

The ids are read from the succession fixture by their place in the line, so
that a later bump of the same seat leaves these tests about this one.

Run:  python3 -m pytest skills/model-router/tests/test_openai_astra63_bump.py -q
"""

import copy
import json
import re
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

import lineage  # noqa: E402
import model_sync  # noqa: E402
from route_task import Task, load_config, route  # noqa: E402

CFG = load_config()
FIXTURE = json.loads((SKILL / "tests" / "fixtures" / "id-succession.json").read_text())
CHAINS = FIXTURE["chains"]
KEY = "openai_frontier"
NEW, OLD = CHAINS[KEY][2], CHAINS[KEY][1]            # this bump: the line's third id from its second
LEDGER = {e["item"]: e for e in CFG["verification_ledger"]["entries"]}
RATES = (8.0, 40.0, 0.4, 10.0)                       # input, output, cached_input, cache_write per MTok
TIER = 3
CLI = "0.177.4"
DAY = "2026-12-14"
CAPTURE = json.loads((SKILL / "tests" / "fixtures" / "catalogs" / "codex" /
                      f"debug-models-slugs-{CLI}.json").read_text())


def _row() -> dict:
    """The row that holds this bump's id: the seat while the id is live, its
    history row after a later bump."""
    live = CFG["models"][KEY]
    return live if live["id"] == NEW else CFG["models"][f"{KEY}@{NEW}"]


def _text(item: str) -> str:
    return " ".join(LEDGER[item]["evidence"].split())


def test_the_row_is_the_probed_generation_with_its_effort_exception():
    """Five of the six tokens the openai family map emits were accepted and
    `none` was rejected on this generation too, so the row keeps the per-model
    map that lifts MINIMAL to `low`; no ceiling. The tier is the one the row
    had: a generation bump moves no tier by itself."""
    row = _row()
    assert row["id"] == NEW and row["capability_tier"] == TIER
    assert row["effort_map"] == {"MINIMAL": "low"} and "effort_ceiling" not in row
    assert CFG["effort_map"]["openai"]["MINIMAL"] == "none"          # what the exception is for
    item = f"{NEW} reasoning-effort values"
    assert LEDGER[item]["status"] == "verified" and LEDGER[item]["probed_on"] == DAY
    probed = _text(item)
    for token in ("low", "medium", "high", "xhigh", "max"):
        assert re.search(rf"\b{token}\b", probed), token
    assert re.search(r"none was rejected", probed) and "unsupported_value" in probed


def test_the_per_model_exception_reaches_the_emitted_token():
    merged = {**CFG["effort_map"]["openai"], **_row()["effort_map"]}
    assert "none" not in merged.values()
    assert merged["MINIMAL"] == "low" and merged["MAX"] == CFG["effort_map"]["openai"]["MAX"]


def test_the_catalogs_two_other_levels_are_recorded_and_never_emitted():
    """The account catalog lists `ultra` and, new with this generation,
    `persistent` for the id. The router's effort axis ends at `max`: no family
    map, no per-model map and no ceiling names either token, and the ledger
    says they were neither emitted nor probed."""
    emitted = set()
    for fam in CFG["effort_map"].values():
        emitted |= set(fam.values())
    for m in CFG["models"].values():
        emitted |= set((m.get("effort_map") or {}).values())
    assert not emitted & {"ultra", "persistent"}
    text = _text(f"{NEW} reasoning-effort values")
    assert "`ultra`" in text and "`persistent`" in text
    assert "never emits" in text and "not probed" in text


def test_the_prices_are_the_documented_rates_with_the_long_context_tier():
    """promote writes the four short-context axes it is given; the long-context
    tier and the record's age limit are added by hand. For this generation the
    model page and the pricing page both print the long-context figures. The
    rates equal the previous generation's; the router reads none of them."""
    price = _row()["price_per_mtok"]
    assert (price["input"], price["output"], price["cached_input"], price["cache_write"]) == RATES
    assert price["verified_on"] == DAY and NEW in price["source"] and price["max_age_days"] == 30
    lc = price["long_context"]
    assert (lc["above_input_tokens"], lc["boundary"]) == (272000, "exclusive")
    assert (lc["input"], lc["cached_input"], lc["cache_write"]) == \
        (2 * RATES[0], 2 * RATES[2], 2 * RATES[3])
    assert lc["output"] == 1.5 * RATES[1]
    doc = LEDGER[f"{NEW} pricing and context window"]
    assert doc["status"] == "documented" and doc["source"] == price["source"]
    text = _text(f"{NEW} pricing and context window")
    assert "272K" in text and "both print" in text and "by hand" in text
    assert f"unchanged from {OLD}" in text


def test_the_old_id_is_a_history_row_with_its_own_prices():
    hist = CFG["models"][f"{KEY}@{OLD}"]
    assert hist["id"] == OLD and hist["history_of"] == KEY
    assert hist["dispatchable"] is False and "lineage" not in hist
    assert hist["capability_tier"] == TIER and hist["effort_map"] == {"MINIMAL": "low"}
    price = hist["price_per_mtok"]
    assert OLD in price["source"] and price["verified_on"] == "2026-11-18"
    assert price["long_context"]["above_input_tokens"] == 272000      # moved with the row, whole
    assert FIXTURE["prior_failure_exit"][f"{KEY}@{OLD}"] == 1         # HUMAN_REQUIRED, as the live id
    # the generation before it is still history too: a line keeps every id it held
    assert CFG["models"][f"{KEY}@{CHAINS[KEY][0]}"]["history_of"] == KEY


def _emitted(r):
    rv = r.get("review") or {}
    return {r.get("selected_model"), rv.get("judge_model"), *(rv.get("reviewer_models") or ())}


def test_no_earlier_id_of_the_line_is_ever_seated():
    """Wherever the seat is reached - including with the live id itself out -
    no superseded id of the line comes back, as a worker, a reviewer or a
    judge."""
    live = CFG["models"][KEY]["id"]
    past = [mid for mid in CHAINS[KEY] if mid != live]
    assert OLD in past
    fable = CFG["models"]["claude_architect"]["id"]
    opus = CFG["models"]["claude_senior"]["id"]
    scenarios = ({}, {"unavailable_models": [fable]}, {"unavailable_models": [fable, opus]},
                 {"unavailable_models": [live]}, {"_family_quota": {"claude": "exhausted"}},
                 {"_local_policy": {"allowed_families": ["openai"]}})
    seen_live = False
    for runtime in sorted(CFG["runtimes"]):
        for cls in CFG["worker_selection"]:
            for dims in ((1, 1, 1, 0), (2, 2, 2, 1), (3, 3, 3, 3)):
                for flags in ([], ["review_disagreement"]):
                    for extra in scenarios:
                        out = route(Task(task_class=cls, complexity=dims[0], uncertainty=dims[1],
                                         blast_radius=dims[2], reversibility=dims[3], runtime=runtime,
                                         flags=list(flags), **copy.deepcopy(extra)), CFG)
                        assert not set(past) & _emitted(out), (runtime, cls, dims, flags, extra)
                        seen_live = seen_live or live in _emitted(out)
    assert seen_live        # the sweep does reach the seat it is about


def test_a_failure_of_the_old_id_ends_where_a_failure_of_the_live_one_does():
    """Nothing outranks the top tier, so a failed frontier attempt has no
    stronger retry: a control loop that crosses the release holding a failure
    of the old id reaches the same terminal the live id does."""
    live = CFG["models"][KEY]["id"]
    kw = dict(task_class="ARCHITECTURE", complexity=3, uncertainty=3, blast_radius=3, reversibility=3,
              runtime="codex", prior_failures=1)
    was = route(Task(**kw, prior_models=[OLD]), CFG)
    now = route(Task(**kw, prior_models=[live]), CFG)
    assert was["terminal"] == now["terminal"]
    assert was.get("selected_model") == now.get("selected_model")


def test_the_old_id_is_accepted_as_unavailable_input_and_changes_nothing():
    """A host that still lists the old id as unavailable (it was the seat
    until this release) gets the route it would get without the entry."""
    kw = dict(task_class="ARCHITECTURE", complexity=3, uncertainty=3, blast_radius=3, reversibility=2,
              runtime="codex")
    plain = route(Task(**kw), CFG)
    withheld = route(Task(**kw, unavailable_models=[OLD]), CFG)
    assert plain["selected_model"] == withheld["selected_model"]
    assert (plain.get("review") or {}).get("reviewer_models") == \
        (withheld.get("review") or {}).get("reviewer_models")


def test_the_model_id_row_is_the_automatic_paths_probe():
    """The id passed P0 on the installed CLI's own bundled catalog; the row is
    promote's, under the CLI version that probed it, and it says the probe was
    the scheduled tick's and not a run someone started."""
    row = LEDGER[f"{NEW} model id"]
    assert row["status"] == "verified" and row["cli_version"] == CLI and row["probed_on"] == DAY
    text = _text(f"{NEW} model id")
    assert f"{OLD} -> {NEW}" in text and "P1" in text and "P3" in text
    assert CAPTURE["cli"].split()[-1] == CLI
    assert NEW in CAPTURE["bundled_slugs"] and NEW in CAPTURE["account_slugs"]
    assert "P0" in text and "bundled catalog" in text and "scheduled tick" in text


def test_the_reasoning_seat_did_not_move_because_its_line_has_no_newer_id():
    """The request behind this bump asked whether the previous generation's
    ids should all be replaced. The catalog captured that day answers per
    line: the frontier line has a newer id (this bump), the reasoning line
    does not - its live id is the newest of its template in both catalogs."""
    for key, moved in (("openai_reasoning", False), (KEY, True)):
        template = CFG["models"][key]["lineage"]["template"]
        held = CHAINS[key][CHAINS[key].index(NEW) - 1] if moved else CHAINS[key][-1]
        newer = sorted({s for s in CAPTURE["bundled_slugs"] + CAPTURE["account_slugs"]
                        if lineage.is_successor(template, held, s)})
        assert newer == ([NEW] if moved else []), (key, newer)
    sol = CHAINS["openai_reasoning"]
    if CFG["models"]["openai_reasoning"]["id"] == sol[3]:            # still the id 1.26.1 seated
        assert f"openai_reasoning@{sol[3]}" not in CFG["models"]


def test_the_maker_seat_row_exists_for_the_new_id():
    row = LEDGER[f"{NEW} maker seat"]
    assert row["status"] == "verified" and row["probed_on"] == DAY and row["cli_version"] == CLI
    text = _text(f"{NEW} maker seat")
    # the confirmation the probe asks for was typed by a script, with the user's permission
    assert "probe-maker" in text
    assert "answered by an expect script" in text and "not typed by a person" in text


def test_the_quality_disclosure_supersedes_what_promote_would_name():
    """The disclosure points at the rows whose item names the superseded id,
    and at the previous bump's disclosure for this key, as promote computes
    them from the ledger before the bump."""
    item = f"{KEY} quality evidence after the {NEW} id bump"
    others = [e for e in CFG["verification_ledger"]["entries"]
              if not re.search(r"(?<![A-Za-z0-9._-])" + re.escape(NEW) + r"(?![A-Za-z0-9_-])", e["item"])
              and f"({DAY})" not in e["item"]]
    want = model_sync._superseded_items(KEY, [OLD], others)
    assert LEDGER[item]["supersedes"] == want
    assert f"{KEY} quality evidence after the {OLD} id bump" in want
