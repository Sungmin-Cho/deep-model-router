"""Issue #84: every codex argv this skill ships or runs carries `--ignore-rules`.

`--ignore-user-config` does not switch off `$CODEX_HOME/rules/*.rules`. A command line whose every
simple command matches an `allow` prefix there runs OUTSIDE codex's sandbox, with nothing in the
session record to mark it, so without this flag `-s read-only` is not read-only on a machine whose
user has approved prefixes. Losing the flag anywhere is silent; these tests are what makes it loud.
"""
import importlib.util
import re
import shlex
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_dispatch import (CODEX_TEXT_ARGS, GUARD_ARGS, HAPPY, _fake_codex_bin, _in_process, run_dispatch,
                           write_fake)
from test_docs import _assert_argv_binds_mechanism, _mechanisms, _whole_token

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

import evaluate_models  # noqa: E402
import model_sync  # noqa: E402
import probe_maker  # noqa: E402
import route_task  # noqa: E402

FLAG = "--ignore-rules"
CFG = route_task.default_config()
ADAPTERS = (SKILL / "references" / "adapters.md").read_text()
WARNING = "codex child without --ignore-rules"

_spec = importlib.util.spec_from_file_location(
    "measure_codex_recipe", SKILL / "scripts" / "tools" / "measure_codex_recipe.py")
measure_codex_recipe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(measure_codex_recipe)

CODEX_RECIPES = [(host, name, key, mech)
                 for host, entries in CFG["transports"].items()
                 for name, spec in entries.items() if name != "native"
                 for key, mech in _mechanisms(spec).items() if mech.startswith("codex ")]


def _render(mech, *, sandbox, extra=()):
    """The shipped string as a child argv for one model, the prompt on stdin."""
    subs = {"<id>": "demo-9", "<effort>": "low", "<sandbox>": sandbox}
    out = []
    for tok in shlex.split(mech):
        if tok == "<prompt>":
            return [*out, *extra, "-"]
        for k, v in subs.items():
            tok = tok.replace(k, v)
        out.append(tok)
    raise AssertionError(mech)


def test_the_three_codex_recipes_are_the_ones_this_file_guards():
    assert {(h, k) for h, _, k, _ in CODEX_RECIPES} == {
        ("claude_code", "mechanism"), ("claude_code", "mechanism_reviewer"), ("grok", "mechanism")}


@pytest.mark.parametrize("host,name,key,mech", CODEX_RECIPES)
def test_every_codex_recipe_ignores_the_users_rules(host, name, key, mech):
    assert mech.split().count(FLAG) == 1, (host, name, key, mech)


def test_the_codex_recipes_stay_one_argv():
    """The reviewer's is the worker's plus its two flags, and the grok host's is the worker's."""
    cc = CFG["transports"]["claude_code"]["to_openai"]
    head, tail = cc["mechanism"].rsplit(" ", 1)
    assert cc["mechanism_reviewer"] == f"{head} --ignore-user-config --ephemeral {tail}"
    assert CFG["transports"]["grok"]["to_openai"]["mechanism"] == cc["mechanism"]


def _codex_fences(text):
    """Each fence's codex child argv, from `codex exec` on, whatever the fence's language."""
    return [f.replace("\\\n", " ")[f.replace("\\\n", " ").index("codex exec"):].split()
            for f in re.findall(r"^```\w*\n(.*?)^```", text, re.S | re.M) if "codex exec" in f]


def _section(header):
    start = re.search(r"^" + re.escape(header) + r"$", ADAPTERS, re.M).end()
    nxt = re.search(r"\n### ", ADAPTERS[start:])
    return ADAPTERS[start:start + nxt.start()]


def test_the_codex_fences_are_the_yaml_token_for_token():
    cc = CFG["transports"]["claude_code"]["to_openai"]
    assert _codex_fences(_section("### Claude Code")) == [
        cc["mechanism"].split(), cc["mechanism_reviewer"].split()]
    assert _codex_fences(_section("### grok")) == [
        CFG["transports"]["grok"]["to_openai"]["mechanism"].split()]


def test_every_documented_codex_invocation_carries_the_flag():
    """The supervisor example too: it is the one a caller copies."""
    fences = _codex_fences(ADAPTERS)
    assert len(fences) >= 4
    assert [f for f in fences if FLAG not in f] == []


@pytest.mark.parametrize("mode", ["text", "json"])
def test_the_model_sync_probe_is_the_shipped_recipe(mode):
    child = model_sync._child_argv("openai", "demo-9", "low", codex_mode=mode, session_id="s")
    mech = CFG["transports"]["claude_code"]["to_openai"]["mechanism"]
    assert child == _render(mech, sandbox="read-only", extra=["--json"] if mode == "json" else [])


@pytest.mark.parametrize("runtime", ["claude_code", "grok"])
def test_the_maker_probe_is_the_shipped_recipe(tmp_path, runtime):
    argv = probe_maker.maker_argv(
        cfg=CFG, family="openai", model_id="demo-9", effort_native="low", attempt_id="a",
        receipt_dir=tmp_path, child_cwd=tmp_path, prompt_file=tmp_path / "p",
        deadline_seconds=60, runtime=runtime)
    mech = CFG["transports"][runtime]["to_openai"]["mechanism"]
    assert argv[argv.index("--") + 1:] == _render(mech, sandbox="workspace-write")


def test_the_evaluator_child_carries_the_flag(tmp_path, monkeypatch):
    seen = []

    class Proc:
        returncode = 4

        def __init__(self, cmd, **kw):
            seen.append(cmd)

        def communicate(self):
            return b"", b""

    monkeypatch.setattr(evaluate_models.sys, "platform", "darwin")
    monkeypatch.setattr(evaluate_models.subprocess, "run",
                        lambda *a, **k: SimpleNamespace(stdout="fixture-cli", returncode=0))
    monkeypatch.setattr(evaluate_models.subprocess, "Popen", Proc)
    evaluate_models.run(SimpleNamespace(models="openai_worker_fast", repetitions=1, effort="LOW",
                                        deadline=1, output_dir=str(tmp_path / "run")))
    children = [cmd[cmd.index("--") + 1:] for cmd in seen]
    assert children and all(c[:2] == ["codex", "exec"] and c.count(FLAG) == 1 for c in children)


def test_the_measurement_tool_compares_the_two_shipped_recipes():
    cc = CFG["transports"]["claude_code"]["to_openai"]
    current = measure_codex_recipe.current_argv("codex", "demo-9")
    assert current == _render(cc["mechanism"], sandbox="read-only", extra=["--json"])
    candidate = current[:-1] + measure_codex_recipe.CANDIDATE_FLAGS + current[-1:]
    assert [t for t in candidate if t != "--json"] == _render(
        cc["mechanism_reviewer"], sandbox="read-only")


@pytest.mark.parametrize("host,name,key,mech", CODEX_RECIPES)
def test_a_ledger_row_says_what_stands_behind_the_recipe(host, name, key, mech):
    """By machine path. The Claude Code recipes were measured: their row is verified, and its argv is
    that recipe, flag and sandbox included. The grok one was not: its row says `assumed` and quotes
    no argv, so nobody reads it as a measurement. A probe from a grok host changes this test."""
    needle = f"transports.{host}.{name}.{key}"
    rows = [r for r in CFG["verification_ledger"]["entries"]
            if _whole_token(needle, str(r["item"])) and FLAG in str(r["item"])]
    assert len(rows) == 1, needle
    row = rows[0]
    if host == "grok":
        assert row["status"] == "assumed" and "argv" not in row and "attempt_id" not in row
        return
    assert row["status"] == "verified" and row["attempt_id"] and "0.179.0" in row["cli_version"]
    _assert_argv_binds_mechanism(mech, row["argv"], needle)
    toks = row["argv"].split()
    assert toks[toks.index("-s") + 1] == ("read-only" if key == "mechanism_reviewer"
                                          else "workspace-write")


# --- `dispatch_agent.py run` warns, and only warns -------------------------

def test_run_warns_about_a_codex_child_without_the_flag_and_runs_it(tmp_path):
    codex = _fake_codex_bin(tmp_path)
    proc, receipt = run_dispatch(tmp_path, [codex, "exec", "-s", "read-only", "-"],
                                 schema="none", extra=CODEX_TEXT_ARGS)
    assert proc.returncode == 0, proc.stderr
    assert receipt["result"]["state"] == "SUCCEEDED"
    assert proc.stderr.count(WARNING) == 1
    assert "outside the sandbox" in proc.stderr and "references/adapters.md" in proc.stderr


def test_run_is_silent_when_the_flag_is_there(tmp_path):
    codex = _fake_codex_bin(tmp_path)
    proc, _ = run_dispatch(tmp_path, [codex, "exec", "-s", "read-only", FLAG, "-"],
                           schema="none", extra=CODEX_TEXT_ARGS)
    assert proc.returncode == 0, proc.stderr
    assert WARNING not in proc.stderr


def test_the_flag_does_not_lift_the_receipt_guard_refusal(tmp_path):
    codex = _fake_codex_bin(tmp_path)
    proc, receipt = run_dispatch(tmp_path, [codex, "exec", "-s", "read-only", FLAG, "-"],
                                 schema="none", extra=GUARD_ARGS + CODEX_TEXT_ARGS)
    assert proc.returncode == 2, proc.stderr
    assert receipt is None
    assert "--receipt-guard with a codex child is refused" in proc.stderr


def test_run_is_silent_for_a_child_that_is_not_codex(tmp_path):
    fake = write_fake(tmp_path, "happy.py", HAPPY)
    proc, _ = run_dispatch(tmp_path, [sys.executable, fake, "--add-dir", "/x/codex"])
    assert proc.returncode == 0, proc.stderr
    assert WARNING not in proc.stderr


@pytest.mark.parametrize("argv, applies", [
    (["codex", "exec", "-"], True),
    (["codex", "exec", FLAG, "-"], False),
    (["codex", "exec", "--ignore-user-config", "-"], True),
    (["env", "A=1", "/opt/bin/codex", "exec", "-"], True),
    (["env", "A=1", "/opt/bin/codex", "exec", FLAG, "-"], False),
    (["env", "--", "codex", "exec", FLAG, "-"], False),
    (["npx", "-y", "codex", "exec"], True),
    (["node", "/x/bin/codex.js", "exec", "-"], True),
    (["node", "/x/bin/codex.js", "exec", FLAG, "-"], False),
    # After `--` the words are the prompt; before the program they are the wrapper's.
    (["codex", "exec", "--", FLAG], True),
    # The documented boundary: codex started by a shell string is not recognised.
    (["sh", "-c", "codex exec -"], False),
    (["npx", FLAG, "codex", "exec", "-"], True),
    (["claude", "-p", "x", "--add-dir", "/x/codex"], False),
    ([], False),
])
def test_only_codex_s_own_options_count(tmp_path, argv, applies):
    assert _in_process(tmp_path)._codex_rules_apply(argv) is applies
