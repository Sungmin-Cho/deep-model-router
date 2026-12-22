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
        # by place in the line, so that a later bump of either seat leaves this test about this one
        held = CHAINS[key][CHAINS[key].index(NEW) - 1] if moved else CHAINS[key][3]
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
    entries = CFG["verification_ledger"]["entries"]
    before = entries[:[e["item"] for e in entries].index(item)]    # promote saw only the rows before its own
    others = [e for e in before
              if not re.search(r"(?<![A-Za-z0-9._-])" + re.escape(NEW) + r"(?![A-Za-z0-9_-])", e["item"])
              and f"({DAY})" not in e["item"]]
    want = model_sync._superseded_items(KEY, [OLD], others)
    # promote lists the rows that NAME the superseded id; the two rows that hold that id's
    # scores are named by key, and were added to the pointer list by hand (design review d1).
    held = [f"{KEY} {kind} replay (2026-11-18)" for kind in ("review", "implementation")]
    assert not set(held) & set(want) and all(h in LEDGER for h in held)
    assert LEDGER[item]["supersedes"] == want + held
    assert f"{KEY} quality evidence after the {OLD} id bump" in want
    text = _text(item)
    assert "by hand" in text and "retires nothing" in text      # a pointer list, not a retirement


# --------------------------------------------------------------------------- the two replays

from test_claude_architect_bump import _tier_claims  # noqa: E402  (the tier-3 claim tripwire)

REPO = SKILL.parent.parent
PUBLISHED_IN = "1.27.1"
MARGIN, SEPARATION = 0.05, 0.10
ROWS = {kind: f"{KEY} {kind} replay ({DAY})" for kind in ("review", "implementation")}
WAS = {kind: f"{KEY} {kind} replay (2026-11-18)" for kind in ("review", "implementation")}
REASONING = CHAINS["openai_reasoning"][3]            # the Sol id the 1.27.0 registry held
JUDGE = CHAINS["claude_architect"][1]                # the judge of another family: the architect line's second id
SCORED = re.compile(r"([a-z0-9][a-z0-9.\-]*) (0\.\d{6})\b")


def _scores(text: str) -> dict:
    """`<registry id> <score>` pairs as a row records them (six places), first mention each."""
    ids = {m["id"] for m in CFG["models"].values()}
    out = {}
    for mid, value in SCORED.findall(text):
        if mid in ids:
            out.setdefault(mid, float(value))
    return out


# The anchors' ids by their place in each line: the generation the replay rows name. A later bump of
# an anchor's own seat (1.27.2 moved both Claude ones) appends to its line and leaves these tests
# about the measurement they check. A key with no line keeps the id of its own row.
ANCHOR_AT = {"claude_architect": 2, "claude_senior": 1, "claude_worker_balanced": 1, "openai_worker_balanced": 1}


def _id(key: str) -> str:
    """The id `key` held when these replays were measured."""
    return CHAINS[key][ANCHOR_AT[key]] if key in ANCHOR_AT else CFG["models"][key]["id"]


def _stated(text: str, label: str) -> float:
    return float(re.search(re.escape(label) + r" (0\.\d{6})", text).group(1))


def test_both_replay_rows_are_verified_and_name_their_summary():
    for item in ROWS.values():
        assert LEDGER[item]["status"] == "verified" and LEDGER[item]["probed_on"] == DAY, item
        assert re.search(r"summary\.json sha256 [0-9a-f]{64}\)", _text(item)), item


def _advisory(text: str, tier2: list, tier1: float) -> float:
    """The advisory a top-tier row gets: the gate is the tier-2 mean over the lowest tier-1
    row, the bar the lowest tier-2 row less the margin. Returns the bar after checking that the
    row states the mean, the gate and the bar it implies."""
    gate = sum(tier2) / len(tier2) - tier1
    assert abs(_stated(text, "mean") - sum(tier2) / len(tier2)) < 2e-6
    assert abs(float(re.search(r"gate:? (0\.\d{6}), met", text).group(1)) - gate) < 2e-6
    assert gate >= SEPARATION
    bar = min(tier2) - MARGIN
    assert abs(_stated(text, "bar") - bar) < 2e-6
    return bar


def test_the_review_row_rederives_the_advisory_and_claims_no_tier():
    """A row at the top tier has no tier above for the gate: the verdict is withheld by
    construction and the advisory asks only whether the model is below the weakest tier-2 row.
    The anchors are the live rows of the registry before this bump, the row's own previous id
    left out; that id's score is repeated beside and decides nothing."""
    text = _text(ROWS["review"])
    assert "verdict is withheld by construction" in text and "policy assignment" in text
    assert "Advisory reading" in text and "no evidence for" in text
    s = _scores(text)
    tier2 = [s[_id("claude_senior")], s[_id("gemini_neon")], s[REASONING], s[_id("claude_worker_balanced")]]
    bar = _advisory(text, tier2, s[_id("openai_worker_balanced")])
    assert s[NEW] >= bar and re.search(rf"{re.escape(NEW)} {s[NEW]:.6f} \([^)]*\): not below tier 2", text)
    packages = [float(v) for v in re.search(rf"{re.escape(NEW)} {s[NEW]:.6f} \(packages ([^)]*)\)",
                                            text).group(1).split(", ")]
    assert abs((packages[0] * 9 + packages[1] * 9 + packages[2] * 11) / 29 - s[NEW]) < 0.011  # nine, nine, eleven items
    assert abs(sum(packages) / 3 - s[NEW]) < 2e-6               # the recall is the mean of the packages
    alone = float(re.search(re.escape(JUDGE) + r" alone gives (0\.\d{6})", text).group(1))
    assert alone >= bar and "no straddle" in text               # the three readings agree
    # one package alone reads the other way, and the row says so
    a_alone, a_bar = re.search(r"package A alone reads the other way \((0\.\d{6}) against a bar of (0\.\d{6})\)",
                               text).groups()
    assert float(a_alone) == packages[0] < float(a_bar) and "decide nothing" in text
    # the previous id: beside, with the value its own row records, and never an anchor
    was = float(re.search(rf"previous id, {re.escape(OLD)}, scored (0\.\d{{6}})", text).group(1))
    assert was == _scores(_text(WAS["review"]))[OLD] and OLD not in s
    assert "never an anchor" in text and "nothing is read from it" in text
    assert not _tier_claims(text), _tier_claims(text)


def test_the_implementation_row_rederives_both_bars_and_claims_no_tier():
    """The rows that write set the bar that decides; the read-only gemini row, tier 2 and scored
    on this suite through a fenced harness, gives a second bar, and the row says both agree."""
    text = _text(ROWS["implementation"])
    assert "verdict is withheld by construction" in text and "policy assignment" in text
    assert "Advisory reading" in text and "no evidence for" in text
    s = _scores(text)
    tier2 = [s[_id("claude_senior")], s[REASONING], s[_id("claude_worker_balanced")]]
    bar = _advisory(text, tier2, s[_id("openai_worker_balanced")])
    assert s[NEW] >= bar and re.search(rf"{re.escape(NEW)} {s[NEW]:.6f} \([^)]*\): not below tier 2", text)
    assert s[NEW] == 10 / 16 and s[NEW] - 1 / 16 < bar <= s[NEW]     # ten of sixteen; one run fewer is under the bar
    other = float(re.search(r"the other reading \(bar (0\.\d{6})\)", text).group(1))
    assert abs(other - (min(tier2 + [s[_id("gemini_neon")]]) - MARGIN)) < 2e-6 and s[NEW] >= other
    assert "straddle" in text and "Both read not below" in text
    was = float(re.search(rf"previous id, {re.escape(OLD)}, scored the same (0\.\d{{6}})", text).group(1))
    assert was == s[NEW] == _scores(_text(WAS["implementation"]))[OLD] and OLD not in s
    assert "never an anchor" in text and "nothing is read from the pair" in text
    alone = float(re.search(r"alone as the tier-2 row it reads below tier 2 \(bar (0\.\d{6})\)", text).group(1))
    assert abs(alone - (s[_id("claude_senior")] - MARGIN)) < 2e-6 and s[NEW] < alone  # the one sensitivity that reads below
    assert not _tier_claims(text), _tier_claims(text)


def test_the_tier_did_not_move_and_the_quality_row_says_what_was_scored():
    assert _row()["capability_tier"] == TIER
    text = _text(f"{KEY} quality evidence after the {NEW} id bump")
    for item in ROWS.values():
        assert item in text
    assert "not a measured tier" in text and not _tier_claims(text)


def test_the_id_replay_row_states_the_grid_it_ran():
    text = _text(f"{KEY} id bump replay ({OLD} -> {NEW}, {DAY})")
    routes = 11 * 4 ** 4 * 3 * 3 * 17 * 2      # classes, four dimensions 0-3, runtimes, flag sets, scenarios, fresh + retry
    assert f"{routes:,} routes" in text and "seventeen availability scenarios" in text
    per_scenario = routes // 17
    assert f"the {per_scenario:,} routes of the one scenario" in text and "every route is equal" in text


def _changelog_entry(name: str) -> str:
    text = (REPO / name).read_text()
    start = text.index(f"## [{PUBLISHED_IN}]")
    return text[start:text.index("\n## [", start + 1)]


def _profile_sections() -> str:
    text = (SKILL / "references" / "model-profiles.md").read_text()
    a = text.index("### The OpenAI frontier seat")
    seat = text[a:text.index("\n### ", a + 1)]
    b = text.index(f"## The OpenAI frontier seat's replays on {DAY}")
    end = text.find("\n## ", b + 1)
    return seat + "\n" + text[b:end if end != -1 else len(text)]


def test_nothing_published_claims_the_frontier_tier_is_measured_or_supported():
    for where, text in {"profile": _profile_sections(), "CHANGELOG.md": _changelog_entry("CHANGELOG.md"),
                        "CHANGELOG.ko.md": _changelog_entry("CHANGELOG.ko.md")}.items():
        assert not _tier_claims(text), (where, _tier_claims(text))


def test_nothing_published_compares_the_two_generations():
    """The plan forbade reading the new id's scores against the previous id's as better, worse
    or no worse. A tripwire for those words next to either model's name, not a proof."""
    names = r"GPT-6\.[23] Astra|previous (?:model|generation|id)|predecessor|전 세대|이전 세대"
    words = (r"\b(?:better|worse|improv\w*|regress\w*|declin\w*|drop\w*|gain\w*|outperform\w*)\b"
             r"|더 낫|더 나쁘|향상|하락|후퇴|개선")
    for where, text in {"profile": _profile_sections(), "CHANGELOG.md": _changelog_entry("CHANGELOG.md"),
                        "CHANGELOG.ko.md": _changelog_entry("CHANGELOG.ko.md")}.items():
        for sentence in re.split(r"(?<=[.다])\s+", text):
            if re.search(names, sentence) and re.search(words, sentence, re.I):
                assert re.search(r"forbade|ruled (?:that )?out|not compared|not read|읽지 않", sentence), (where, sentence)


def test_the_published_percentages_are_the_ledgers_scores():
    """Each printed figure is read from the sentence or table cell that says whose it is and on
    which replay, and compared with the ledger's six-place score rounded half up."""
    review, impl = _text(ROWS["review"]), _text(ROWS["implementation"])
    r, i = _scores(review), _scores(impl)
    pct = lambda v: int(100 * v + 0.5)                              # noqa: E731  (half up)
    alone = float(re.search(re.escape(JUDGE) + r" alone gives (0\.\d{6})", review).group(1))
    pkg_a = float(re.search(r"package A alone reads the other way \((0\.\d{6})", review).group(1))
    want = {"review": pct(r[NEW]), "fixes": pct(i[NEW]), "other judge": pct(alone), "package A": pct(pkg_a),
            "review bar": round(100 * _stated(review, "bar"), 1), "fixes bar": round(100 * _stated(impl, "bar"), 1),
            "was review": pct(_scores(_text(WAS["review"]))[OLD]), "was fixes": pct(_scores(_text(WAS["implementation"]))[OLD])}
    assert want == {"review": 49, "fixes": 63, "other judge": 50, "package A": 39, "review bar": 40.5,
                    "fixes bar": 57.5, "was review": 56, "was fixes": 63}

    def read(text, patterns):
        out = {}
        for rx, names in patterns:
            m = re.search(rx, text)
            assert m, rx
            out.update(zip(names, (float(g) for g in m.groups())))
        return out

    en = read(_changelog_entry("CHANGELOG.md"), [
        (r"GPT-6\.3 Astra recalls (\d+)% \(Claude Fable", ["review"]),
        (r"it passes (\d+)% of its runs", ["fixes"]),
        (r"reads no on both \((\d+)% against a ([\d.]+)% bar; (\d+)% against ([\d.]+)%",
         ["review", "review bar", "fixes", "fixes bar"]),
        (r"alone reads the other way \((\d+)% against", ["package A"]),
        (r"GPT-6\.2 Astra scored (\d+)% and (\d+)% on the same replays", ["was review", "was fixes"]),
        (r"the other judge alone gives (\d+)%", ["other judge"])])
    ko = read(_changelog_entry("CHANGELOG.ko.md"), [
        (r"GPT-6\.3 Astra의 recall은 (\d+)%", ["review"]),
        (r"실행의 (\d+)%를 통과", ["fixes"]),
        (r"기준 ([\d.]+)% 대비 (\d+)%, 기준 ([\d.]+)% 대비 (\d+)%로 한 실행 차이",
         ["review bar", "review", "fixes bar", "fixes"]),
        (r"반대로 읽힙니다\(기준 \d+% 대비 (\d+)%\)", ["package A"]),
        (r"같은 두 재현에서 (\d+)%와 (\d+)%였습니다", ["was review", "was fixes"]),
        (r"다른 심판 단독으로는 (\d+)%", ["other judge"])])
    profile = read(_profile_sections(), [
        (r"\| Review recall \| (\d+)% \| \d+% \| [^|]* \| \d+% \| ([\d.]+)% \|", ["review", "review bar"]),
        (r"\| Implementation pass rate \| (\d+)% \| \d+% \| [^|]* \| \d+% \| ([\d.]+)% \|", ["fixes", "fixes bar"]),
        (r"the\s+other\s+judge\s+alone\s+gives\s+(\d+)%", ["other judge"]),
        (r"on\s+package\s+A\s+the\s+model\s+recalls\s+(\d+)%", ["package A"]),
        (r"previous\s+model\s+scored\s+(\d+)%\s+and\s+(\d+)%", ["was review", "was fixes"])])
    for where, got in (("CHANGELOG.md", en), ("CHANGELOG.ko.md", ko), ("profile", profile)):
        for name, value in got.items():
            assert value == want[name], (where, name, value, want[name])
    # the anchors' cells of the profile table are the rows' own scores
    cells = re.search(r"\| Review recall \| \d+% \| (\d+)% \| ([^|]*) \| (\d+)% \|", _profile_sections()).groups()
    assert int(cells[0]) == pct(r[_id("claude_architect")]) and int(cells[2]) == pct(r[_id("openai_worker_balanced")])
    assert [int(x) for x in re.findall(r"(\d+)%", cells[1])] == sorted(
        (pct(r[k]) for k in (_id("claude_senior"), _id("gemini_neon"), REASONING, _id("claude_worker_balanced"))),
        reverse=True)
    cells = re.search(r"\| Implementation pass rate \| \d+% \| (\d+)% \| ([^|]*) \| (\d+)% \|", _profile_sections()).groups()
    assert int(cells[0]) == pct(i[_id("claude_architect")]) and int(cells[2]) == pct(i[_id("openai_worker_balanced")])
    assert [int(x) for x in re.findall(r"(\d+)%", cells[1])] == sorted(
        (pct(i[k]) for k in (_id("claude_senior"), REASONING, _id("claude_worker_balanced"))), reverse=True)


def test_the_published_anchor_percentages_and_the_seat_section_are_the_ledgers_scores():
    """The figures beside the subject's: the anchors named in both CHANGELOG entries, and the
    seat section's own sentence. Each is read from the phrase that names whose it is."""
    review, impl = _text(ROWS["review"]), _text(ROWS["implementation"])
    r, i = _scores(review), _scores(impl)
    pct = lambda v: int(100 * v + 0.5)                              # noqa: E731  (half up)
    arch, senior, neon, worker = (_id(k) for k in ("claude_architect", "claude_senior", "gemini_neon",
                                                   "claude_worker_balanced"))
    want_review = [pct(r[k]) for k in (arch, senior, neon, REASONING, worker)]
    want_fixes = [pct(i[arch]), pct(i[REASONING])]
    assert pct(i[arch]) == pct(i[senior]) and pct(i[REASONING]) == pct(i[worker])   # the pairs the text joins
    en, ko = _changelog_entry("CHANGELOG.md"), _changelog_entry("CHANGELOG.ko.md")
    m = re.search(r"\(Claude Fable 5\.2 (\d+)%; Claude Opus 5\.5 (\d+)%, Gemini 4 Neon (\d+)%, "
                  r"GPT-6\.2 Sol (\d+)%, Claude Sonnet 5\.5 (\d+)%\)", en)
    assert [int(g) for g in m.groups()] == want_review
    m = re.search(r"\(Claude Fable 5\.2 (\d+)%, Claude Opus 5\.5 (\d+)%, Gemini 4 Neon (\d+)%, "
                  r"GPT-6\.2 Sol (\d+)%, Claude Sonnet 5\.5 (\d+)%\)", ko)
    assert [int(g) for g in m.groups()] == want_review
    m = re.search(r"\(Claude Fable 5\.2 and Claude Opus 5\.5 (\d+)%, GPT-6\.2 Sol and Claude Sonnet 5\.5 (\d+)%\)", en)
    assert [int(g) for g in m.groups()] == want_fixes
    m = re.search(r"\(Claude Fable 5\.2와 Claude Opus 5\.5 (\d+)%, GPT-6\.2 Sol과 Claude Sonnet 5\.5 (\d+)%\)", ko)
    assert [int(g) for g in m.groups()] == want_fixes
    # the seat section's sentence
    text = (SKILL / "references" / "model-profiles.md").read_text()
    a = text.index("### The OpenAI frontier seat")
    seat = " ".join(text[a:text.index("\n### ", a + 1)].split())
    m = re.search(r"(\d+)% review recall against a ([\d.]+)% bar, and (\d+)% of implementation runs against ([\d.]+)%", seat)
    assert [float(g) for g in m.groups()] == [pct(r[NEW]), round(100 * _stated(review, "bar"), 1),
                                              pct(i[NEW]), round(100 * _stated(impl, "bar"), 1)]


def test_the_sensitivity_that_reads_below_on_the_fix_replay_is_published_too():
    """Two preregistered sensitivities read below tier 2 and decide nothing: one review package
    alone, and the fix replay against the senior seat's model alone. Design review i1 found the
    second in the ledger only."""
    impl = _text(ROWS["implementation"])
    bar = float(re.search(r"alone as the tier-2 row it reads below tier 2 \(bar (0\.\d{6})\)", impl).group(1))
    runs = round(_scores(impl)[NEW] * 16)
    need = next(n for n in range(17) if n / 16 >= bar)
    assert (runs, need) == (10, 11)
    profile = " ".join(_profile_sections().split())
    m = re.search(r"ten of sixteen runs against a bar of ([\d.]+)%, which eleven would clear", profile)
    assert float(m.group(1)) == round(100 * bar, 2) and "decides nothing" in profile
    assert "ten of sixteen runs where eleven were needed" in _changelog_entry("CHANGELOG.md")
    assert "16회 중 10회 통과, 11회가 필요" in _changelog_entry("CHANGELOG.ko.md")


def test_the_published_timing_does_not_put_the_first_design_round_after_the_sessions():
    """The first design round ran while the last fix runs were finishing; what came after every
    session had ended is what the rounds changed (design review i1). A tripwire for the sentence
    that said otherwise, and for the one that now says it."""
    profile = " ".join(_profile_sections().split())
    assert "rounds by other models followed, after every session had ended" not in profile
    assert "The first ran while the last implementation runs were finishing" in profile
    assert "Every change the two rounds caused was written after every session had ended" in profile
    assert "the first ran while the last fix runs were finishing" in _changelog_entry("CHANGELOG.md")
    assert "첫 차례는 마지막 수정 실행들이 끝나 가는 동안 진행됐고" in _changelog_entry("CHANGELOG.ko.md")
    assert "after the sessions had ended and before" not in _changelog_entry("CHANGELOG.md")
    assert "그 뒤 세션이 모두 끝나고" not in _changelog_entry("CHANGELOG.ko.md")
    # three of the five did (review i2)
    assert "and its first five probes overlapped" not in profile
    assert "Three of its first five probes overlapped those runs and two began after the last had ended" in profile

