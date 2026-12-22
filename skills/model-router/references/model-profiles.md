# Roles and bindings

Routing logic addresses models by **role alias**. Concrete identifiers live in
`config/model-routing.yaml` and are repeated here only for orientation — if the
two disagree, the config wins.

The point of the indirection: when models, prices, or names change, you update
one registry and recalibrate thresholds. The role vocabulary stays fixed. That
separation is what keeps this policy alive across model generations and
portable between runtimes.

## The five roles

These are the permanent interface. They do not change when models change.

| Role | Meaning |
|---|---|
| `worker_fast` | High-volume worker and default orchestrator |
| `worker_balanced` | Balanced senior worker; the first meaningful escalation |
| `senior_engineer` | Senior implementation, difficult debugging, code-review judgment |
| `reasoning_specialist` | Frontier logical verification and adversarial analysis |
| `principal_architect` | System architecture, ambiguity resolution, final judge |

Two more names appear in the policy — `reviewer` and `judge` — but they are
**capacities, not models**. They bind to one of the five above at routing time.

### `worker_fast` — default worker and orchestrator

Use for: task decomposition, routine routing decisions, straightforward coding,
scoped bug fixes, test generation, mechanical refactoring, repetitive edits,
documentation, implementation from a clear specification, low-risk review.

Must not be the sole authority when architecture is highly ambiguous,
requirements conflict, the root cause is unknown after reasonable
investigation, blast radius is critical, any critical-domain flag is set, or
several architectural approaches carry major tradeoffs.

### `worker_balanced` — first escalation

Use for: moderately ambiguous implementation, multi-file changes with real
interaction between the parts, difficult debugging, unfamiliar codebases, work
where code quality outweighs throughput, tool-heavy agent work, medium-risk
review, complex refactoring that does not justify the frontier tier.

This is the **first code-centric escalation target**. If `worker_fast` is
unavailable in the active runtime, this becomes the default worker.

Since 1.13.0 `unfamiliar_codebase` and `tool_heavy` are routing inputs — they
raise the execution score — rather than advice the caller applies by hand.

### `senior_engineer` — senior engineering and code review

Use for: complex debugging, difficult code semantics, maintainability review,
architecture-compliance review, high-risk implementation review, complex
refactoring, and review of `worker_fast` / `worker_balanced` output.

Prefer this over `principal_architect` for routine high-end engineering. The
architect tier is for judgment about *systems*, not about code.

### `reasoning_specialist` — frontier reasoning and verification

Use for: difficult logical verification, edge-case analysis, specification
consistency, concurrency and state reasoning, hard root-cause investigation,
adversarial and critical review.

Especially valuable as the independent reviewer of `senior_engineer`-family
output, because it is drawn from a different model family — see below.

### `principal_architect` — architecture and adjudication

**Must not be the default worker.**

Reserve for: system-level architecture, major new subsystems, highly ambiguous
requirements, unfamiliar architecture with many valid solutions, long-horizon
planning, major migrations, reviewer disagreement requiring adjudication, and
severe uncertainty that survived all prior analysis.

## Why two frontier roles

`senior_engineer` and `reasoning_specialist` are both frontier-tier. Either
could, in principle, do the other's job. The pair exists for two reasons, and
the first is much more important than the second.

**1. Family diversity at the top tier.** Different model families have
different failure modes, and that difference is the entire value of a second
review. Bind both frontier roles to the same family and dual review degrades
into asking one model twice — expensive, and much less likely to catch the
thing the first pass missed. The `HIGH` and `CRITICAL` bands pair these two
roles specifically so the two reviewers come from different families.

**2. Task fit.** `reasoning_centric` routes work to whichever role suits the
bottleneck. This is a real but secondary effect.

If you ever find yourself binding both to one family — because a bridge is
down, say — that is a degradation. Record `cross_family_review: false` and
treat the second review as weaker than it looks.

## Current bindings

One binding table, not one per runtime. Roles are filled by whichever model
best fits the job regardless of provider. Provider choice is nearly free at
delegation time — you have already paid for a fresh context window — so it
should be made on merit.

Not every bridge is verified in every direction. Claude Code → openai,
Codex → claude, Claude Code → xai, grok → claude, grok → openai, Claude
Code → meta, Claude Code → gemini and Codex → gemini have been probed. Codex
→ xai uses the same command and is recorded as assumed. The meta family is
offered on Claude Code hosts only, the gemini family on Claude Code and Codex
hosts, and neither ever where the work writes.
A route that depends on an assumed edge still has to be invocable in the
session that emits it — see `adapters.md`.

Registry keys, not model ids. Resolve them through
`config/model-routing.yaml` — concrete identifiers appear there and nowhere
else, so this table cannot drift out of date when the registry changes:

```
worker_fast           openai_worker_fast       (openai)
worker_balanced       xai_frontier             (xai)
worker_balanced_alt   claude_worker_balanced   (claude)
senior_engineer       claude_senior            (claude)
reasoning_specialist  openai_reasoning         (openai)
principal_architect   claude_architect         (claude)
```

The escalation ladder alternates families by construction — openai → xai →
claude → openai → claude. The first escalation used to repeat a family
(openai → claude → claude → …). Binding the balanced worker to the xai
frontier model restores a family change on that first step. HIGH and CRITICAL
dual-review seats stay on the two frontier families, so review depth does not
move.

**`worker_balanced_alt` is the Claude balanced model, and it is not a
same-family fallback.** `worker_fast` is openai. The alt exists so the first
escalation still has a seat when `xai_frontier` is unreachable. Reaching for
it by default would skip the xai step the ladder was just given.

Degraded bindings for when a bridge is down are in `adapters.md`.

### The meta reviewer seat

`meta_worker_balanced` is a fourth family's tier-0 model, bound to no role. On
a Claude Code host it is the second fallback of `worker_balanced`, after the
Claude balanced model, through a read-only recipe and no write recipe
(`adapters.md`, "The meta seat reads, on Claude Code only"). A role resolves to
the first usable model in its list, so this seat takes that role's reading
seats only where neither the xai seat nor the Claude balanced model resolves:
both withheld, the Claude family exhausted or outside `allowed_families`, or a
`review_context` naming both families as authors. Codex and grok hosts never
seat it.

**Its tier is 0 since 1.22.0.** The 2026-10-14 real-review replay (below)
confirmed tier 1 against the previous Sonnet generation, a history row. Read
against the live tier-1 rows, as tiers are now measured (`evaluation.md`, "How
a tier is measured"), the same preregistered rule lowers it: its recall falls
more than five points under the OpenAI balanced model, the lowest measured live
tier-1 row, and is about a quarter of the Claude balanced seat's. That last
figure is why the Claude model leads the list again (user decision,
2026-10-14). The seat keeps its place in the list (user decision, 2026-10-15):
where it resolves the role, a review seat whose band asks for tier 1 or more
now goes to a model that meets the floor. 1.19.0 had put
this seat first, for a cross-family reviewer wherever the xai seat was out; a
caller who still wants that withholds the Claude balanced model's id for the
route.

What 1.21.0 moved back, against 1.20.0 (the replay compares 33,792 routes per
scenario, each fresh and after its own worker failed; 3,072 for REVIEW-only
author scenarios):

- **With the xai seat out** — the state of any host that withholds it — the
  lead of a REVIEW or INVESTIGATION route returns from this seat to the Claude
  balanced seat (142 fresh routes, 30 retries), as do 85 reviewer seats; on 69
  routes the Claude balanced seat, now the worker, hands its reviewer seat to
  the OpenAI reasoning seat. 1,349 write routes lose the note that this seat
  could not write there, because nothing is skipped any more.
- **With OpenAI exhausted** (the xai seat available), 578 routes seat the
  Claude balanced model where this seat reviewed beside the Claude architect:
  the cross-family review those routes had is given up for the stronger
  same-family reviewer.

What 1.22.0 moves, against 1.21.0 (the same 33,792-route grid per scenario):
only routes where this seat resolved the balanced role. On Claude Code with
the xai seat withheld and the Claude family exhausted, 5,956 routes change. On
700 a MEDIUM review seat goes from this seat to the OpenAI reasoning seat, and
on 138 the lead of a REVIEW route, which counts as its first reviewer, goes to
the OpenAI balanced model. Where this seat still sits beside a stronger
reviewer on a HIGH or CRITICAL route, which already asked a human, the
shortfall record now says tier 0. A retry after this seat fails is unchanged:
it reaches the OpenAI reasoning seat either way. Across
both hosts 2,018 routes lose the cross-family review this seat or the gemini
seat supplied; of 2,462 review seats that change, 2,426 go to a slate that
meets the band's floor (four of them LOW-band REVIEW leads, which have none)
and 36 to a slate the route records as below it (18 of those now ask a human,
18 already did; 24 routes stop asking). With the Claude family exhausted and the xai seat
available, 1,274 Claude Code routes change only the tier that record carries.

A reading lead is not a reviewer, so an INVESTIGATION still takes this model
where it resolves the role — now at tier 0, which the route's
`selected_capability_tier` reports — with two exceptions. A low Claude quota
no longer swaps a reading lead onto it, because that swap wants a model of the
same tier: the OpenAI balanced model takes it (174 Claude Code routes with the
xai seat withheld). And an INVESTIGATION with an unknown root cause, whose
promotion asks for at least the balanced role, skips the tier-0 seats on its
first attempt (since 1.24.0 the meta seat alone: the gemini seat is tier 1 and
meets the floor) unless no usable model meets that floor or meeting it would
leave no independent reviewer (the route notes either); its retry is held by
the retry ladder instead, and the seats stay available to its reviewers.

Routes carrying an unknown root cause lose some review depth too. With the
xai seat out and the Claude family exhausted, 1,200 drop from HIGH to MEDIUM
review — one reviewer instead of two — because their reviewer no longer comes
through a fallback, which used to cost enough routing confidence to raise the
band; on 88 of them, IMPLEMENTATION and DEBUGGING routes, the execution band's
raise then yields to keep the bands equal, and the OpenAI fast model stays the
worker where 1.21.0 raised it to the OpenAI balanced model. The execution band raises a worker only to a
strictly stronger tier, so a few routes no longer raise their fast worker to
this seat, and some that kept a fast worker for this seat's cross-family
review now raise it to the OpenAI balanced model.

That yield on 88 routes is the execution guard working as designed: a
stronger worker may not change the review's depth, a deeper review included
(issue #66, replayed in 1.23.0; `routing-policy.md`, "How the two tables
combine"). Since 1.23.0 the investigation promotion also never trades a
stronger model the fast role resolves to for the balanced role's (issue #67).
Under the deepest shortage replayed — the xai seat and the fast and frontier
OpenAI seats withheld, the Claude family exhausted — 32 Claude Code first
attempts move from GPT-5.6 Terra to GPT-6.1 Sol, the worker the same task gets
without the flag; their review then falls to the meta seat below its band and
asks a human, and their retries end at a human, nothing stronger being left.
With the frontier OpenAI seat available as well, 2 more move and Astra
reviews them.

### The gemini reviewer seat

`gemini_neon` is the gemini family's dispatchable model since 1.27.0, a
tier-2 seat bound to no role: Google's Gemini 4 Neon, which Google places
between Gemini 4 Hydrogen and Gemini 4 Carbon, through the Antigravity CLI. It
holds the places the seat's earlier models held. On a Claude Code host it is the
third fallback of `worker_balanced`, after the Claude balanced model and the
meta seat; on a Codex host it is the second, right after the Claude balanced
model (`adapters.md`, "The gemini seat reads, after the Claude model", and
"Antigravity seat profile" for what contains it). It reads only: the Claude
Code direction ships a maker recipe, but its write authority is withheld
(below), and the Codex direction has none. Grok hosts never seat it. The seat's
earlier models are retired and stay valid history input, never seated:
`gemini_worker_balanced` (Gemini 3.8 Flash, 1.20.0–1.23.x), `gemini_frontier`
(Gemini 4 Argon, 1.24.0–1.25.x) and `gemini_hydrogen` (Gemini 4 Hydrogen,
1.26.x, replaced at the user's request on 2026-11-23). The unbound gemini row
the suite names is untouched and still never seated.

**Its tier is 2 since 1.27.0**, set by a measurement rather than the vendor's
claims. The 2026-11-23 real-review replay (the 1.22.0 method on the same three
packages, judges and preregistered margins, read for a row with no tier yet —
`evaluation.md`, "How a tier is measured") put its recall at 51.5%: above the
live tier-2 bar (40.5%, set by the Claude balanced model), level with the Claude
senior model (51.6%), and a little more than twice the Hydrogen model it
replaces (24.0%). Per package it ranged from 44% to 56%. Every sensitivity
reading gave tier 2 except package C alone, where the gate does not separate
the tiers. No live tier-3 row has a measured tier, so this replay could not
have placed it above tier 2, and its score beside the tier-3 policy rows'
(55.9% and 56.2%) moves nothing. Its sessions were audited from the CLI's own
conversation store: every tool call was a read inside its package, every scored
session resolved to the model's high-effort spelling on one CLI version, and no other session's
id, review line or summary was in any store. It was measured at high effort, as
every anchor, and the recall is a claim about high effort only: Artificial
Analysis's index for the model falls steeply at low effort (44 against 60 at
high), and a CRITICAL review asks MAX, which this seat runs at `xhigh`, an
effort no replay measured.

**Its effort ceiling is VERY_HIGH.** The CLI takes `xhigh` for this model and
refuses `max` before any request, so a MAX ask runs at `xhigh`, as on Hydrogen.
As a reviewer on a CRITICAL band that asks for MAX it adds `effort_below_floor`
to the gate that band has already raised.

**The maker seat is shipped without write authority.** It was probed on the
new model (the profile, the kernel fence and the before-spawn refusals hold;
this model tried the outside writes, the reviewer agent's host file among them,
and the fence refused each; it declined only the `/dev/stdout` write — and, asked
again, the host-file write — so `/dev/stdout` is covered by the implementation
replay harness's model-free write control under the same profile), but a seat
that writes moves tier only when an implementation replay agrees with the
review replay, and write authority on a gemini direction is per family, so it
can be proposed only while this is the family's only dispatchable model — which
the adopted placement makes it. Its implementation replay read tier 1 — nine of
sixteen runs passed, one short of the tier-2 bar — against the review replay's
tier 2 ("Tiers measured on 2026-11-23"), so the replays disagree and, by the
rule fixed before either ran, nothing moves: the seat keeps the review replay's
tier 2 for the reading it does, write authority is not proposed, and
`write_verified` stays false.

**Its quota is the account's, per model, and it needs a paid plan.** The API
has no free tier for this model and Antigravity offers it to paid Google AI Pro
and Ultra plans; on a sign-in without it, withhold the model
(`--unavailable-models` with the seat's id) — how the CLI refuses such a sign-in was
not probed. On this repository's personal sign-in the quota was refused on
2026-11-23 after the probes, eight reviews (about 4.7 million tokens, cache
reads aside) and a pilot, the refusal naming a reset about five hours after that
day's first call, as for Hydrogen. A refused attempt ends FAILED and its receipt
says it was the quota and when it resets (`quota_refusal`, `adapters.md`).
Withhold the model until the reset rather than retrying it. A review took 8 to
13 minutes at high effort: give the seat a generous deadline. Two of its six
measured reviews first ended INVALID_OUTPUT (no parseable review section) and
passed when run again.

**What the router keys by family, not by model.** Write authority is per
host-to-family direction (`transports.<host>.to_gemini`), so a grant would
cover every dispatchable gemini row. `family_quota.gemini: exhausted` withholds
the whole family, `low` reorders only the worker choice, and
`--unavailable-models` withholds one model: a standing `exhausted` set for
Hydrogen's quota also withholds Neon. Review diversity counts families, so two
gemini models are one family; an author exclusion by family
(`author_families: [gemini]`, say from a target Hydrogen wrote) excludes Neon
too, and `allowed_families` admits or refuses both together.

What 1.27.0 changes for this seat, against 1.26.1 — the 1.26.0 replay grid with
its six argon-withheld scenarios replaced by six that withhold Hydrogen (forty
scenarios), 1,157,659 routes, fresh and after the route's own fresh worker
failed (an untyped failure, so retries take the tier ladder). Every count is over
the whole replay unless it names the thirty-four scenarios without the Hydrogen
withholding (959,121 routes) or the six with it (198,538):

- **With every seat available nothing moves.** 130,355 routes change (98,135 in
  the thirty-four, 32,220 in the six, where the seat now resolves where 1.26.1
  left it empty). The new model is seated on 94,534 routes; 45,543 routes lose
  Hydrogen, 335 of them to the OpenAI balanced model rather than this seat:
  under an xai `low` quota the swap goes to the first model of the xai seat's
  tier, 1, which this seat no longer is. Under a Claude `low` quota the swap
  goes to the first model of the Claude balanced model's tier, 2, which this
  seat now is, ahead of the Sol model (322 routes).
- **It meets floors Hydrogen did not.** A MEDIUM reviewer must reach the band's
  floor and, when the implementer is known, the implementer's tier; a HIGH or
  CRITICAL reviewer tier 2. So 30,214 human gates lift (most were
  `review_below_band`) and 3,922 routes that ended INDEPENDENCE_UNAVAILABLE now
  resolve: 3,026 with this seat in them, and 896 retries whose fresh lead
  changed with the seat's tier, now reviewed by the two OpenAI models (888) or
  two Claude models (8). Where the review's seats are allocated jointly from
  every eligible model (`adapters.md`, "The gemini seat reads, after the Claude
  model"), the seat can now take a HIGH seat, or judge, while the models ahead
  of it are available. A CRITICAL review asks MAX, above this seat's ceiling,
  so the seat is in no CRITICAL joint pool; it reaches a CRITICAL seat only as
  a role's model (below).
- **On 12,026 routes a tier-3 model leaves the reviewer roster as this seat
  joins it**, and the review becomes cross-family on 11,552 of them. On 11,416
  the seat takes the tier-3 reviewer's place and the other reviewer stays —
  most often the OpenAI frontier model's place beside the Sol model on a HIGH
  review: where Hydrogen could not meet the tier-2 floor, or was withheld, a
  tier-3 model stood in for want of another tier-2 one, and this seat meets the
  floor. On 11,386 of those no reviewer is then above the floor; 22 keep the
  Claude architect model beside the seat, and 8 keep a tier-0 OpenAI model. On
  162 the tier-3 model and a lower one both leave and two tier-2 models join.
  On 448 a retry seats the Claude architect model where the OpenAI frontier
  model was, and the seat takes the Claude balanced model's place. On 272
  CRITICAL retries the seat frees a judge: the review's reviewers come to the
  Claude senior and architect models (the second where a reviewer role would
  repeat the implementer's model), and the judge-seating step
  re-seats the strongest reviewer seat, the architect's, with the weakest model
  that meets the CRITICAL floor — the balanced role's, now this seat — so the
  architect model adjudicates. Those reviews gain an adjudicator
  (`no_adjudicator` lifts), the seat runs at `xhigh`, and `effort_below_floor`
  joins their gate. The seat takes no judge seat in the replay.
- **The worker is a tier higher on 7,148 routes**: on 4,056 the seat itself
  works at tier 2 where a tier-1 model did (Hydrogen on 3,144; the OpenAI
  balanced model on 912, nearly all where Hydrogen was withheld); on 2,848 a
  retry after this seat failed climbs from the Sol model to the OpenAI frontier
  model; on 244 the OpenAI balanced model gives way to the Sol model. It is a tier lower on
  528, all write seats: the execution cell keeps the OpenAI fast writer to keep
  this seat's cross-family review — the trade 1.24.0 disclosed — on 320, and
  write retries follow on 208.
- **A retry after this seat fails now needs a tier-3 model**, where it needed
  tier 2. That costs where no other tier-3 model is free. With the OpenAI
  frontier model withheld and the Claude family exhausted, no usable model is
  above tier 2, so the retry ends HUMAN_REQUIRED (`retry ladder exhausted`), on
  either host and with or without the unknown-root-cause flag: the condition
  decides, not a scenario. The replay has 34, all in the one scenario that
  combines the two (the xai seat and the OpenAI fast model withheld too, the
  root cause unknown). With the Claude family exhausted but the frontier model
  available, the retry climbs to the frontier model; a MEDIUM review of its work
  then needs a tier-3 reviewer, none other is left, and 760 retries gain a
  `review_below_band` human gate (762 new gates in all, the other 2 among the
  34). Under Hydrogen the retry went to the Sol model, which the frontier model
  could review. A typed capability failure that the same-model retry admits
  (`control-loop.md`, "The same-model retry") first retries this seat one
  effort higher, within its `xhigh` ceiling, instead of climbing.
- **Other terminals.** 290 REVIEW retries after the Claude architect model
  failed, with the OpenAI family exhausted and the Claude senior model out, end
  HUMAN_REQUIRED (no usable model above tier 3) where they ended
  SUPPLY_EXHAUSTED: the review's second seat now resolves to this seat. 24
  REVIEW routes that ended INDEPENDENCE_UNAVAILABLE now end ESCALATE_ROUTING:
  the review now resolves, and their routing confidence, 0.59 either way, is
  under the 0.60 dispatching asks.
- **Cross-family review** is gained on 38,959 routes and lost on 774. On 746
  of the 774 the route had ended INDEPENDENCE_UNAVAILABLE (whose record carried
  the flag) and now resolves within one family — two OpenAI reviewers on 738,
  two Claude reviewers on 8; on 28 a retry's review moves to the two OpenAI
  models.
- `effort_below_floor` joins 10,854 gates the critical review band has already
  raised. The summed output price of the seated worker and reviewers rises
  1.58%: this model's output price is $15 per million tokens against
  Hydrogen's $7.50.

Keeping both gemini models dispatchable was replayed and not taken (user
decision 2026-11-23): Neon first moves 130,020 routes (+1.58%), Hydrogen first
79,930 (+1.01%); listing Neon also last in the senior and reasoning lists moves
92,957 with Hydrogen kept (+1.92%) and 168,130 with it replaced (+2.69%), and
turns thousands of INDEPENDENCE_UNAVAILABLE terminals into HUMAN_REQUIRED where
the Sol model is out. Keeping both would leave write authority closed to Neon (it
is per family) and still treat both as one family for quota exhaustion and
review diversity. The ledger row "1.27.0 gemini seat placement
counterfactuals" has the numbers.

### The OpenAI frontier seat

`openai_frontier` fills the upper OpenAI-only roles and is the next reasoning
candidate when the default `openai_reasoning` seat is unavailable or has
failed. It is also an architect fallback. `openai_reasoning` remains the
default reasoning model, the tier-2 OpenAI-only senior, and the fallback when
the frontier is unavailable. A failed tier-2 OpenAI attempt can now escalate
to a stronger OpenAI model while the default role bindings remain intact.

The frontier is tier 3, alongside `claude_architect`. This is a policy
assignment informed by the provider's model positioning, not a measured
cross-provider ranking. It does not raise the configured HIGH/CRITICAL
reviewer floor, whose minimum remains the tier-2 senior role. Replacing the
default reasoning model would also upgrade MEDIUM reviewer seats; the
execution guard can then reject a stronger worker to preserve that reviewer
tier. Keeping the default binding avoids that regression. Measure complete
task cost and latency before adopting a broader default replacement.

The verification ledger separates the successful low-effort CLI probe from
documented effort support and reference API prices. This model's MINIMAL
request maps upward to native `low`; its per-model `effort_map` overlays the
family map. A model missing from a stale local catalog must be checked in the
actual runtime; hosts without access must report it in `unavailable_models`.

**Its tier is still a policy assignment, not a measured tier.** On 2026-11-18
the `openai_frontier` id moved to the next Astra generation, released the day
before. The overlay had published it that morning after the contained gates
passed, and promote moved it into the registry. Every effort token the router
emits for the family was then probed on it: five accepted and `none` refused,
as on its predecessor, so the row keeps its per-model effort map. The attended
maker probe passed the same day, its confirmation answered by a script with
the user's permission. The published prices fell by a fifth, to $8 / $40 per
million input / output tokens ($0.40 cached); the router reads no price, so no
route moves on that.

Until this generation the seat's model was a judge of the review replays and
never a subject. Both replays were run on the new generation. The method
cannot decide a row at the top tier (its gate reads the tier above), so the
plan fixed, before any dispatch, the one question the suite can answer: is the
model below the weakest tier-2 row? It is not, on either replay: 56% review
recall against a 28.2% bar (59% as graded), and 63% of implementation runs
against 57.5%. The review recall is level with the Claude architect seat's and
above every tier-2 row; the implementation rate is level with the two lowest
tier-2 rows, one run above the bar, and below the architect seat's. The reading
is weak: it is compatible with tier 2 as much as with tier 3, it is no evidence
for tier 3, and it says nothing about the predecessor, which was never a
subject. No route moves except by the id. See "The OpenAI reasoning and
frontier seats' replays on 2026-11-18".

On 2026-12-14 the id moved again, to GPT-6.3 Astra, released three days
earlier. The Sol line has no newer generation, so the reasoning seat stayed
where it was. The released router's own scheduled check had published the new
id that morning after the contained gates passed, and promote moved it into
the registry. The six effort tokens were probed again: five accepted, `none`
refused, so the per-model effort map stays. The catalog lists two more levels
for this model, `ultra` and `persistent`; the second is a long-running mode
the provider says to use without an effort value, and the router emits
neither. The attended maker probe passed, its confirmation again answered by a
script with the user's permission. The published prices are the predecessor's:
$8 / $40 per million input / output tokens ($0.40 cached), doubled for input
and 1.5 times for output on a request above 272K input tokens.

Both replays were run on the new generation and asked the same one question.
It is not below the weakest tier-2 row on either: 49% review recall against a
40.5% bar, and 63% of implementation runs against 57.5%, one run above it. On
the review replay it is under the Claude architect seat and under two of the
four tier-2 rows; on the implementation replay it is level with the two lowest
writing tier-2 rows. The reading is as weak as before: it is compatible with
tier 2 as much as with tier 3 and is no evidence for tier 3. The previous
generation's scores stand beside it and are not compared with it; the plan
ruled that out before any run. No route moves except by the id. See "The
OpenAI frontier seat's replays on 2026-12-14".

### The Claude senior seat

**Tier 2 holds; it is not a measured tier of this generation.** The seat moved
to Claude Opus 5.6 on 2026-12-22, the day after its release. Contained probes
confirmed the id, the served model, every effort token the family map emits,
and a write-seat run through the maker recipe. The published prices were
re-read from the provider's documentation and are unchanged: $4 / $20 per
million input / output tokens. No route moves except by the model id. A caller
that keeps Claude Opus 5.5 on its unavailable list no longer excludes this
seat; it must name Claude Opus 5.6.

Both replays then scored the model: 48% review recall against a 40.5% bar, and
63% of implementation runs against 57.5% (ten of sixteen; nine would be below
it). Neither could have moved the tier. See "The Claude senior and balanced
seats' replays on 2026-12-23".

Three conditions come from the provider's documentation and were not probed:
Claude Code 2.1.354 or later, a 30-day data-retention setting (an organization
under zero data retention is refused unless Anthropic has cleared it), and on
an Enterprise plan the organization's own permission for the model. A host
that does not meet them declares the model unavailable
(`--unavailable-models`), and the router seats the next candidate.

This generation cannot turn thinking off, and its own default effort is
medium. The router always passes an explicit `--effort` on this seat, so that
default never takes effect on a routed dispatch.

Like the architect seat, this generation keeps refusal classifiers, and the
provider's fallback can rerun a declined request on another Claude model. The
row therefore carries the same `security_sensitive` substitution disclosure.

### The OpenAI reasoning seat

**Its earlier quality numbers are inherited, not current.** On 2026-09-26 the
`openai_reasoning` id moved to the next Sol generation, on 2026-09-30 to that
generation's point release, and on 2026-11-18 to the point release after it,
released the day before. For the current id the overlay published it after the
contained gates passed (the id accepted with no metadata warning, a boot
overhead level with the predecessor's) and promote moved it into the registry;
the attended maker probe passed the same day, its confirmation answered by a
script with the user's permission. The CLI echoing the requested id is id
acceptance, not proof of the served model. The published prices are unchanged:
$2 / $10 per million input / output tokens, $0.10 cached. The review recall and
implementation pass rate recorded for this seat before that date (the
2026-10-14 and 2026-10-15 replays, below) measured the predecessor.

Like the two generations before it, the current one rejects the `none` effort
token that the OpenAI family map sends for MINIMAL (re-probed on it; the other
five tokens are accepted), so this row maps MINIMAL to `low`, as the OpenAI
frontier seat does.

**Its tier is 2, scored on the new generation, and neither replay moves it.**
Both replays were re-run on it the day of the bump, with the readings and the
grading fixed before any dispatch (the audit's rules were tightened after it).
The review replay recalls 48% of the accepted findings, up from
the predecessor's 33%: above the Claude balanced seat (46%), below the Claude
senior seat (52%), and short of the 50.9% bar a raise needs. As graded, before
a correction for an answer the user's shared memory handed its sessions, it is
52%, over that bar; a verdict the two figures do not share is left undecided by
the plan, and it counts for nothing. The implementation replay passes 63% of
the runs, as the predecessor did (69% as graded). That replay cannot move a
tier-2 row either way: on it the one scored tier-3 row and the best tier-2 row
are level, so the suite does not separate the two tiers, and the plan recorded
that verdict as hold before the first run. No route moves except by the id.
See "The OpenAI reasoning and frontier seats' replays on 2026-11-18".

### The OpenAI balanced seat

**Its earlier quality numbers are inherited, not current.** On 2026-10-27 the
`openai_worker_balanced` id moved to the next Terra generation, released the
day before. The overlay never published it: model-sync defers an OpenAI id the
installed CLI's bundled catalog lacks, and the CLI of that day carried this one
in the account catalog only. The bump was written into the registry by hand in
promote's shape, after the same contained gates passed through the released
probe harness: the id accepted with no metadata warning, a boot overhead about
10% above the predecessor's, and every effort token the router emits accepted,
`none` included, so the row carries no per-model effort map. The published
prices fell to $1 / $5 per million input / output tokens ($0.05 cached), half
the predecessor's input price. The review recall and implementation pass rate
recorded for this seat before that date (the 2026-10-14 and 2026-10-15
replays, below) measured the predecessor; the ledger says so in its own row.

**Its tier is 1, measured on the new generation.** Both replays were re-run
on it the day of the bump, under rules written before any dispatch. The
review replay recalls 25% of the accepted findings, up from the
predecessor's 17%: above the then gemini seat's 23% (Gemini 4 Argon, the
other measured tier-1 row then) and short of the 28.2% bar a raise needs, so it holds. The
implementation replay passes 44% of the runs, up from 31%: above the OpenAI
fast seat (38%) and short of the 57.5% bar. That replay has no tier-1 anchor
of its own — no other live tier-1 row has an implementation score — so the
method's verdict is withheld by construction and the plan's advisory reading,
which uses the predecessor as the tier-1 reference, says hold. Neither half
points up or down, so no route moves except by the id. A raise would have
needed both. See "Tiers measured on 2026-10-27".

### The Claude architect seat

**Its tier is a policy assignment, not a measured tier.** On
2026-11-10 the `claude_architect` id moved to the next Fable generation. The
overlay had published it that morning after the contained gates passed (the id
served, a boot overhead level with the predecessor's), and promote moved it
into the registry. Every effort token the router emits for the family was then
probed on it and accepted, so the row carries no per-model effort map. The
attended maker probe passed on it the same day, its confirmation answered by a
script with the user's permission. The
published prices fell by a fifth, to $8 / $40 per million input / output
tokens ($0.20 cached); the router reads no price, so no route moves on that.
Like its predecessor it keeps refusal classifiers, and the provider's fallback
can rerun a declined request on another Claude model, so the row keeps the
`security_sensitive` substitution disclosure.

Tier 3 was never measured for this seat: until now the two tier-3 models
judged the review replays and were absent from the implementation replays.
Both replays were run on the new generation. The method cannot decide a row
at the top tier (its gate reads the tier above, and the only other tier-3 row
has no score), so the plan fixed, before any dispatch, the one question the
suite can answer: is the model below the weakest tier-2 row? It is not, on
either replay: 56% review recall against a 28.2% bar (59% as graded), and 69%
of implementation runs against 57.5% (75% as graded). Each first figure
already carries a correction that lowers it, for answers the user's shared
memory handed a session; amendments made after the review replay was
dispatched, before any grade was read and with one sentence of one draft
review seen, set that correction and tightened the audit the plans already
had. The reading
is weak: it is compatible with tier 2 as much as with tier 3, it is no
evidence for tier 3, and it says nothing about the predecessor, which was
never a subject. The figures come with limits: most of the review answer key
was written by the predecessor, which is also one of the two judges; seven of
the eight reference fixes were written by the Claude senior seat's model; the
tier-2 rows' own sessions were audited less strictly; and the session that
ran the measurement was the model being measured. No route moves except by
the id. See "The architect seat's replays on 2026-11-10".

## Why `worker_fast` is bound to the OpenAI fast tier

Worth recording, because it is the one binding decision that rests on
measurement rather than structure. Prices below are quoted as of the probe date
in the config's verification ledger; the authoritative ids and rates live in
the registry.

**Price — verified.** The OpenAI fast tier is $0.20 / $1.20 per million
input/output tokens against the Claude fast tier's $1.00 / $5.00: five times
cheaper on input, 4.2× on output, and $0.02 vs $0.10 on cached input. For the
role that carries the volume, that difference compounds across every routine
task. Both rates are the standard (≤272K-input) tier; above 272K input tokens
the provider re-bills the whole request at 2×/1.5× — luna stays far cheaper
than haiku on both sides of that line, so the binding direction is unchanged.

**Quality — probed 2026-08-18, near ceiling.** A discriminating 446-node
hidden-test head-to-head (8 spec-dense stdlib tasks, one attempt per model,
the same CLI transports this router uses) scored haiku 442/446 and luna
436/446 — haiku marginally ahead (+1.3pp), each model's failures tracing to
two spec-edge root causes. Mean per-task wall time favoured luna 19.6s
against haiku 91.2s. One attempt per model and correlated node failures make
this suggestive, not decisive; the ledger records it as
`price_verified_quality_probed`. The binding still rests on the verified
price advantage, now with the measured quality cost on record.

**Those numbers are inherited, not current.** On 2026-09-26 the
`openai_worker_fast` id moved to the next Luna generation. A contained probe
confirmed that the id is accepted, the low and max effort tokens, and a
write-seat run through the maker recipe. The published prices were re-read:
$0.10 / $0.50 per million input / output tokens, half the input price and
under half the output price quoted above, so the price argument is stronger
than it was. The 446-node head-to-head was not re-run. Read its scores as the
predecessor generation's; `capability_tier` 0 comes from the lineage, and the
ledger says so in its own row. The 2026-10-14 real-review replay measured this
seat as a live tier-0 anchor: about a third of the Claude fast seat's review
recall, level with the previous Sonnet generation. It writes, so that moves
nothing on its own.

So the binding rests on the verified price advantage, not on a demonstrated
quality advantage — which is exactly what the "cheapest capable model carries
the volume" principle asks for. The 446-node probe did separate them, by 1.3pp
against this seat, and the registry line stayed as it was: a gap that small,
recoverable by the escalation ladder, does not outweigh a 5x price advantage.
A larger measured gap is what would move the binding, and moving it is one
line in the registry; the policy does not move either way.

The Claude fast tier (`claude_worker_fast`) remains bound as the `claude_only`
fallback, so a dead bridge costs latency and money, not capability.

**Its id moved to the next Haiku generation on 2026-10-14** (model_sync found
and probed it on 2026-10-08; the attended maker probe passed and promote moved
it into the registry). The published price fell to a tenth of its
predecessor's on input and output for prompts up to 100,000 tokens; a longer
prompt pays five times that for the whole request, recorded as the row's
`long_context` block. The context window grew to a million tokens. Its
`capability_tier` 0 is inherited from the lineage. One measurement exists: in
the 2026-10-14 real-review replay below, this seat — run as a reported subject
— recalled close to the Claude balanced seat and three times the previous
Sonnet generation. **It does not raise the tier** (1.22.0). The replay
separates this seat from neither the Claude balanced seat nor the tier-2 mean,
so if it supported tier 1 it would support tier 2 as well; and this seat
writes, so a review replay measures half of what its tier gates (`evaluation.md`,
"How a tier is measured"). What a raise would have moved was replayed first:
with every seat available, retries after the OpenAI fast seat fails would
climb to this seat instead of a balanced one on Claude Code and grok hosts
(1,860 routes), and with OpenAI exhausted it would take review seats from the
Claude balanced model on thousands more — all of it resting on a writing
strength nobody had measured. The implementation replay of 2026-10-15 has now
measured it, and it stays at tier 0: the raise misses the gate there by 0.6
points (see "Tiers measured on 2026-10-15").

## Why `worker_balanced` is bound to the xai frontier model

The same posture as `worker_fast`, pointed at the first escalation.

**Price — verified, and tiered.** Below 200K input tokens the xai frontier
model is priced as a balanced-tier seat ($2.00 / $6.00 per million
input/output tokens) against the Claude balanced model's $2.00 / $10.00, and
against a claimed frontier tier. Input is equal; the remaining advantage is
output price. For the first escalation that difference is the point of the
binding.

**At or above 200K input tokens the comparison inverts.** xAI re-bills the *entire*
request at $4.00 / $12.00 (cached $1.00) once the prompt reaches that line —
not just the tokens past it — while the Claude balanced model bills its full
1M window at flat standard rates. So above 200K this seat costs more on both
axes and runs out of window 500K earlier. The advantage is real and it is
conditional; stating only the first half is what made the previous version of
this section read as unconditional. (The OpenAI GPT-5.6 seats carry an
analogous whole-request tier above 272K input; that boundary is recorded in
the registry for reference and moves no binding — the `large_context` rule
remains keyed to the xAI 200K line.)

That is one deterministic fact, so it is a rule rather than advice: a task
flagged `large_context` binds `worker_balanced` to `worker_balanced_alt`
(the Claude balanced seat) instead. The router never sees a token count, so
the flag is the caller's statement about which side of the line the route is
on — set it when the prompt, the retrieved context, or the files in scope
plausibly reach 200K tokens. The swap is a binding choice, not a fallback:
nothing became unavailable and nothing is recorded as though it had. If the
alt seat is itself unavailable the primary comes back, and that *is* recorded
as a fallback. Under a degraded (single-provider) binding there is no alt seat
to prefer and the rule is a no-op.

The same alt-seat rule also fires for `latency_sensitive`. The 2026-08-20
B.1 repeat eval (6 multi-file tasks × 3 reps) tied quality 15/18 each and
recorded a lower Claude-balanced SUCCEEDED p50 in every task type. That is
not a quality win for the alt; it is a latency fact at a quality tie, so a
caller who values first-escalation wall-clock delay over output price can
opt into the same swap. Bindings and `capability_tier` stay where they are.

**Quality — probed 2026-08-18, tied at ceiling.** The same 446-node
head-to-head scored the xai frontier model 446/446 and sonnet-5 445/446 — a
tie at the suite's ceiling, one attempt per model (mean wall time: 103.2s for
the xai seat against sonnet-5's 38.6s). No regression detected against the
claimed frontier tier; a single suite at ceiling is not grounds to raise
`capability_tier`.

**That measurement is inherited, not current.** A newer xai generation was
observed as the CLI's default on 2026-09-22 and the registry id moved to it.
Id acceptance and the effort ceiling were re-probed on it; the published
prices and the context window were re-read from the provider's documentation.
All are unchanged, so the price argument above is current. Neither the
446-node head-to-head nor the repeat eval was re-run, and the ledger says so
in its own row. Read every quality number in this section as the predecessor
generation's until a fresh head-to-head exists — and note that the binding
and the tier below do rest on them, so what is inherited is the seat's
fitness itself, not merely a promotion nobody took.

**The alt seat's numbers are inherited too.** The `claude_worker_balanced` id
moved to Claude Sonnet 5.5 on 2026-09-30 and to Claude Sonnet 5.6 on
2026-12-22. Contained probes confirmed each id, its served model, its effort
tokens, and a write-seat run through the maker recipe. The published prices
are unchanged at $2 / $10 per million input / output tokens; cached input is
$0.10 where the row for Claude Sonnet 5.5 had recorded $0.20, and nothing
shows whether the rate changed or was misread. The full 1M window is billed at
standard rates. A caller that keeps Claude Sonnet 5.5 on its unavailable list
no longer excludes this seat; it must name Claude Sonnet 5.6. The 446-node
head-to-head, the repeat eval and the latency fact the `latency_sensitive`
swap rests on all measured Claude Sonnet 5. This generation needs Claude Code
2.1.354 or later. It keeps refusal classifiers, like the Claude senior seat,
and its row carries the same substitution disclosure. The paragraph below is
about Claude Sonnet 5.5; the replays of Claude Sonnet 5.6 are in "The Claude
senior and balanced seats' replays on 2026-12-23".

**`capability_tier` is 2 since 1.23.0, on two measurements.** A seat that
writes moves only when a review replay and an implementation replay point the
same way (`evaluation.md`, "How a tier is measured"). The real-review replay
of 2026-10-14 put Claude Sonnet 5.5 level with the tier-2 rows, and the
implementation replay of 2026-10-15 — eight accepted findings from this
repository, each fixed from its pre-fix tree and graded by the tests its real
fix added — scored it 0.625, equal to GPT-6.1 Sol (the weaker live tier-2 row)
and against 0.6875 for the Claude senior seat and 0.3125 for the OpenAI
balanced model. Both replays read "raise" under the rule fixed before the
second ran, and the user applied it (2026-10-15). The ledger row
"Implementation replay of the writing rows (2026-10-15)" has the numbers and
the disclosures: the raise rests on the weaker tier-2 row as the anchor (with
the senior seat alone it would hold, one run short), and the reference fixes
the hidden tests come from were written by the senior seat's model.

MEDIUM's reviewer floor does not move: it is the minimum nominal tier among
`worker_balanced`, `senior_engineer` and `reasoning_specialist` in the
default binding, where the xai seat holds `worker_balanced` at tier 1. What
moves is every comparison that reads this model's resolved tier — the
"Tiers measured on 2026-10-15" section below lists it.

## Tiers after the 2026-09-30 bumps

The two generations promoted on 2026-09-30 moved further than a point release
usually does, by their vendors' own numbers. The new Sonnet generation lands
within a few points of the Claude senior seat on most of its launch table,
and ahead of the previous Sol generation on several. The new Sol point
release is reported level with the OpenAI frontier model on one coding
benchmark, at about a fifth of the cost per task. The ledger row
"Vendor-published benchmarks for the 2026-09-30 bumps" holds the figures.
Both vendors still place these models in their middle line.

No tier and no binding moved. Before deciding, each candidate change was
replayed through the router on 16,896 grid points. Each point was routed
fresh and once more after that configuration's own worker failed, and the
routes were compared point by point. The ledger row "Tier and binding
counterfactuals after the 2026-09-30 bumps" has the counts.

- **The Claude balanced seat to tier 2** would cut the summed output price
  of the seated models by about 11%. It would also seat this model where a
  tier-3 reviewer sits today on 6,942 routes. On 4,082 retries after this
  seat fails, the next seat would be the tier-3 architect instead of the
  senior. The whole saving rests on this model being tier-2 strength, and
  the measurement below says it is not there yet. (Measured again with live
  anchors and an implementation replay, and adopted in 1.23.0: see "Tiers
  measured on 2026-10-15".)
- **The Claude balanced seat as the default `worker_balanced`** would raise
  that price sum slightly. The step from the fast worker would still cross
  family, but the next step, from the balanced worker to the senior seat,
  would stay inside the Claude family. Keeping that step cross-family is
  why the xai seat holds the role.
- **The OpenAI reasoning seat to tier 3** would raise that price sum by
  under 2%. On 1,018 retries after the Sol seat itself fails, the route
  would become terminal instead of climbing to the OpenAI frontier seat,
  because nothing sits above tier 3.

**Measured on 2026-09-30.** The decision rule was fixed before each round
ran. The first suite used seeded-defect modules with hidden tests. Every
model fixed all 24 defects, and the three strongest also found all 24 in
review. The tier-1 anchor found 22, a gap too small to pass the rule's
validity gate, so this suite decided nothing.
The second replayed a real review from this repository against its original
target: twelve defects that review had found and the author had fixed.
Average recall over two runs:

| Model | Recall |
|---|---|
| Sol seat | 42% |
| Claude senior seat | 31% |
| This seat | 21% |
| Previous Sonnet generation (tier-1 anchor) | 8% |

This seat closes 44% of the distance from the anchor to the tier-2 seats,
short of the 75% the rule required. It stays at tier 1, now on measured
evidence rather than inherited evidence. Read under the method adopted in
1.22.0 (`evaluation.md`, "How a tier is measured"), that check anchored on a
history row and replayed a review for a seat that writes, so it is recorded and
decides nothing: the tier is 1 by lineage. The ledger row recording the balanced
seat's tier measurement has the method and its limits. A vendor's launch table is still recorded as `documented`, never as
the reason a tier moved.

**Measured on 2026-10-14 (issue #58).** The same method, preregistered with its
amendments before any grade: three real reviews from this repository, each
frozen when it ran (two implementation reviews and one design review, with 9,
9 and 11 accepted findings), every subject on its shipped reviewer recipe at
high effort, two runs each, graded blind by two judges from other families
(calibrated exactly on the original reviews). Pooled recall:

| Seat | Tier | Recall |
|---|---|---|
| Claude senior seat | 2 | 52% |
| Claude balanced seat | 1 | 46% |
| Claude fast seat | 0 | 40% |
| Sol seat | 2 | 33% |
| Previous Sonnet generation (tier-1 anchor) | 1 | 13% |
| Meta reviewer seat | 1 | 12% |
| Gemini reviewer seat (Gemini 3.8 Flash, retired) | 1 | 10% |

The rule's bar for tier 1 is the anchor minus five points, so both reviewer
seats confirmed tier 1. What the rule could not say, the table does: the anchor
itself sits far below the current Claude balanced and fast seats. Acting on
that, the Claude balanced model now leads the balanced worker's fallback list
again, and the gemini maker seat stays without write authority. The ledger
rows "… tier measurement (real-review replay, 2026-10-14)" carry the limits:
the ground truth came from two of the reviewers measured here, findings outside
it are not credited, and the seats were compared with their own tool surfaces.

**Re-read against live anchors (1.22.0, issue #63).** The anchor above is a
history row: the previous Sonnet generation is never seated, so it says nothing
about the models the router treats as tier 1 today. Tiers are now measured
against the live rows that hold them, the lowest one measured setting the bar
(`evaluation.md`, "How a tier is measured"). The two live OpenAI rows the replay
had not covered were run on the same packages, judges and method:

| Seat | Tier | Recall |
|---|---|---|
| OpenAI balanced seat | 1 | 17% |
| OpenAI fast seat | 0 | 13% |

The live tier-1 bar is therefore the OpenAI balanced seat's 16.8%, still well
separated from tier 2 (42%); that seat's own tier is inherited, not measured,
and the xai seat, also live at tier 1, could not be measured. Five points under
the bar is 11.8%: the meta seat (11.7%) and the gemini seat (9.8%) fall below
it, so the same preregistered rule that confirmed them against the history row
lowers both, and they are tier 0. With one of the two judges alone the meta
seat would have been confirmed. The plan for these runs, written after the two
seats' numbers were known, had added a band that would have called both
inconclusive; the review found it, and the preregistered rule stands (user
decision, 2026-10-15). One judge shares the OpenAI rows' family; it agreed
with the other on every item.

What the table does not decide: review recall splits the measured rows into
two groups that ignore the tiers — the current Claude seats and the Sol seat
(33–52%, tiers 0 to 2) and everything else (10–17%, tiers 0 and 1). The
writing rows in both groups keep their tiers until an implementation replay
agrees with the review replay. That is why the Claude fast seat stays at tier 0
(see "Why `worker_fast` is bound to the OpenAI fast tier") and the Claude
balanced seat at tier 1: the replay separates neither from the tier-2 mean, and
a raise of the balanced seat would move about as many routes (13,368) as the
2026-09-30 counterfactual found. The ledger rows "Reviewer seat tiers against
live anchors (real-review replay, 2026-10-14)" and "Tier counterfactuals after
the 2026-10-14 replays" have the numbers.

## Tiers measured on 2026-10-15

**The implementation replay (issue #65).** Eight accepted findings from this
repository whose fix added a test, chosen before any run (four in the routing
code, one in the local model state, two in model-sync, one in the dispatch
supervisor). Each subject got the pre-fix tree without history and the finding
as its reviewer wrote it, worked through a write-capable headless recipe at
high effort in a disposable copy, twice, and was graded by the tests the real
fix added plus the pre-fix suite — no judge. Every session was audited for
reads outside its copy; none read an answer.

| Seat | Tier (before) | Pass rate |
|---|---|---|
| Claude senior seat | 2 | 69% |
| Sol seat | 2 | 63% |
| Claude balanced seat | 1 | 63% |
| Claude fast seat | 0 | 56% |
| OpenAI fast seat | 0 | 38% |
| OpenAI balanced seat | 1 | 31% |

The rule fixed before the runs reads each row against the others of its tier
and the tier above. The Claude balanced seat sits level with the Sol seat, the
weaker tier-2 row, in this replay as in the review replay: both say raise, and
it is **tier 2** (user decision, 2026-10-15). The Claude fast seat's raise
narrowly fails the gate here (the tier-1 mean sits 9.4 points above the other
tier-0 row, the OpenAI fast seat, where the gate needs 10), so it stays at
**tier 0**. The OpenAI rows hold: the gate cannot separate tier 1 from tier 2 while the Claude
balanced seat sat in tier 1, although the OpenAI balanced seat scored lowest
of all six.

**What the raise moves.** Every comparison that reads this seat's tier. With
every seat available, 4,082 retries after this seat fails climb to the tier-3
architect instead of the senior seat, 2,254 retries after the xai seat fails
take this seat instead of the senior one, the medium reviewer for a tier-2
worker is often this seat instead of the senior one, and high and
critical review pairs that substituted a tier-3 seat for the senior one when
the execution band had raised the worker onto it now keep the senior seat
(the band no longer raises this seat's work: the senior seat is no stronger).
With the xai seat withheld 15,246 routes move, and 3,888 critical routes that
had no adjudicator now have one. The summed output price of the seated models
falls 11% with every seat available and 8% with the xai seat withheld; with
OpenAI exhausted it rises 3%, and 1,024 routes that had no independent
reviewer become dispatchable. **1.23.0 as released** (historical numbers):
retries after the xai seat fails landed on this seat through the balanced
role's fallback list, which cost 0.06 routing confidence on top of the failure
they already paid for. In the **1.23.0 replay**, 454 retries sat at 0.60 and 264
first REVIEW attempts with the xai seat withheld and OpenAI exhausted sat at
0.65; the fallback charge reduced them to 0.54 and 0.59, respectively, below
the routing threshold. **1.23.1 (issue #70) repairs the retry charge:** a seat
reached because the binding's model *failed* is not itself a scarcity fallback,
so the retry downgrade is retained without charging that same failure twice.
Actual scarcity still counts when the failed model is also currently withheld,
or a successor is withheld; a retry-caused downgrade can coexist with that
outage fallback. The 1.23.1 replay restored 452 of the 454 retries to 0.60; two
remain below threshold because the large-context investigation has its XAI seat
withheld, OpenAI exhausted, and the Sonnet seat failed. The 264 first REVIEW
attempts remain fresh routes at 0.59: no model failed there, and two families
are unavailable. Because 0.60 and 0.80 both read the remaining fallbacks,
removing the retry-only charge can change the review band, and the existing
execution guard may then change the worker tier too; neither path goes below
the risk band or override floors. **The following cross-family review counts
are the 1.23.0 tier counterfactual, not the 1.23.1 retry replay:** review is
gained on 4,572 routes and lost on 264 with every seat available (4,548 and
528 with the xai seat withheld; 2,566 and 4,360 with OpenAI exhausted). A
`low` xai quota now swaps a reading lead to the first same-tier model of another
family instead of this one — the gemini seat since 1.24.0 (from 1.23.0 to
1.23.1 the OpenAI balanced model). The host advisory that names a `/model` breaks the new tie
between this seat and the senior seat by role, so a Claude host below a tier-1
or tier-2 ask is still pointed at this model. The ledger rows "Implementation
replay of the writing rows (2026-10-15)" and "Tier counterfactuals after the
2026-10-15 implementation replay" have the numbers.

## Tiers measured on 2026-10-27

The gemini seat's model changed in 1.24.0 (Gemini 3.8 Flash retired at the
user's request), so its row had no tier. It was measured by the 1.22.0 review
replay — the same packages, judges, margins and live anchors, the judges'
calibration re-run first (12 of 12 exact) — read for a row with no tier yet:
the highest tier whose bar it clears on a suite that separates that tier from
the one below.

| Seat | Tier | Recall |
|---|---|---|
| Claude senior seat (anchor) | 2 | 52% |
| Claude balanced seat (anchor) | 2 | 46% |
| Sol seat (anchor, the tier-2 bar's row) | 2 | 33% |
| **Gemini reviewer seat (Gemini 4 Argon; retired in 1.26.0)** | **1** | **23%** |
| OpenAI balanced seat (anchor, the tier-1 bar's row) | 1 | 17% |
| Gemini reviewer seat, first model (retired) | 0 | 10% |

The tier-2 bar is 28.2% and the tier-1 bar 11.8%; tier 3 could not be decided,
because the two tier-3 models are the judges. Every reading of the
sensitivity — each tier-2 row alone as the bar, each judge alone — gives tier 1;
by package the seat would read tier 0, 1 and 2. The seat ships read-only, so
the review replay is its whole measurement; the implementation replay that
would let it write is recorded as not run (the account's quota for the model
was spent). With this seat at tier 1, a `low` xai quota swaps a reading lead to
it, the first same-tier model of another family in the list, on both hosts. The
ledger rows "gemini_frontier tier measurement (real-review replay,
2026-10-27)" and "gemini_frontier implementation replay (not run, 2026-10-27)"
have the numbers and limits.

The OpenAI balanced seat's model moved to the next Terra generation the same
day, and that row writes, so both replays were run on it. The table above
lists its predecessor as the tier-1 bar's row. For the new model, its own row
is left out, so the gemini seat sets the tier-1 bar.

| Replay | New Terra generation | Predecessor | Bar to raise | Bar to lower | Reading |
|---|---|---|---|---|---|
| Review recall | 25% | 17% | 28.2% | 18.3% | hold |
| Implementation pass rate | 44% | 31% | 57.5% | 26.3% | hold (advisory) |

The implementation row is advisory. No other live tier-1 row has an
implementation score, so the method's verdict is withheld and the plan's
preregistered reading uses the predecessor as the tier-1 reference. Six of
the review replay's eight sensitivity readings hold on a valid gate; with the
Sol row alone, or package C alone, the gate itself fails, so those two say
nothing either way (in package C alone the recall would clear that package's
raise bar). One sensitivity of the implementation replay would read raise:
the share of hidden tests passed rather than whole fixes. The tier stays 1.
Isolation was settled by an independent reader going through every tool call
of every session: none read answer-bearing material, and the few reads
outside a working copy were benign (a git status that found no repository,
the process list, a session's own pytest temp directory). That reader was
needed because three design-review rounds showed that a pattern-based audit
cannot rule out a path built at run time. The ledger rows "openai_worker_balanced tier
measurement (real-review replay, 2026-10-27)" and "openai_worker_balanced
implementation replay (2026-10-27)" have the numbers.

## The architect seat's replays on 2026-11-10

The Claude architect seat's model moved to the next Fable generation, and that
row writes, so both replays were run on it. This is the first time a tier-3
row was a subject: until now the two tier-3 models judged the review replays
and were absent from the implementation replays.

| Replay | New Fable generation | Tier-2 rows | Tier-1 anchor | Bar | Reading |
|---|---|---|---|---|---|
| Review recall | 56% (59% as graded) | 52%, 46%, 33% | 23% | 28.2% | not below tier 2 |
| Implementation pass rate | 69% (75% as graded) | 69%, 63%, 63% | 44% | 57.5% | not below tier 2 |

Neither row is a verdict on tier 3. The method raises or lowers a row against
the tier above it and against the other rows of its own tier; the top tier has
no tier above, and its only other row is a judge with no score. The readings
are the plan's preregistered advisory: they could have shown the model below
tier 2, which would have gone to the user, and they did not. The review recall
is above every tier-2 row and the implementation rate level with the best of
them, but no rule reads that, and on this suite the order of the rows does not
follow the tiers anyway.

Three things can only have helped the model, and are why "not below" is as far
as the reading goes. Two thirds of the review replay's answer key (19 of 29
accepted findings) come from reviews its predecessor wrote, and that
predecessor is one of the two judges (the other judge alone gives the same
recall). The user's shared memory, which every Claude subject loads, had grown
since the anchors ran: one added line states a finding of the third review
package, and another file states part of one task's fix. Each is scored
against the model where a session read it, which is the difference between
the two figures in each cell; that correction lowers the score, and it was
added by amendment after the reviews were dispatched and before any grade
was read (the plan records what the session had seen meanwhile: attempt states
and verdict tokens, one session's flagged tool calls, and one sentence of one
draft review). And the session that ran the measurement was the model being
measured: the plans fixed the advisory reading, the grading and a full hand
read by two other models before dispatch, amendments on three design-review
rounds tightened that audit and left undecided any reading that rests on the
correction alone, before any grade or hand-read verdict was read, grading was
left to the judges and the hidden tests, and the audit and the reviews were
done by other models. Two more limits belong with the
figures: seven of the eight implementation tasks' reference fixes were
written by the Claude senior seat's model, so the hidden tests encode a Claude
model's reading, and the tier-2 rows' own sessions were audited less strictly
(not at all on the review replay; by a pattern scan with its flags read by
hand on the implementation replay), so the standard applied here is stricter
than the one behind the tier-2 numbers it is compared with.

Isolation was settled as on 2026-10-27, by reading every tool call: 1,243
calls over twenty-two sessions, and every text the CLI injected into them,
read in full by two models of different families that are not the subject. No
session read answer-bearing material, reached the network or launched another
agent. The ledger rows "claude_architect review replay (2026-11-10)" and
"claude_architect implementation replay (2026-11-10)" have the numbers.

## Tiers measured on 2026-11-15

The gemini seat's model changed in 1.26.0 (Gemini 4 Argon replaced at the
user's request), so its row had no tier. It was measured by the same review
replay — the same packages, judges and margins, the judges' calibration re-run
first (12 of 12 exact), anchors the live rows of 1.25.3 — read for a row with no
tier yet.

| Seat | Tier | Recall |
|---|---|---|
| Claude senior seat (anchor) | 2 | 52% |
| Claude balanced seat (anchor) | 2 | 46% |
| Sol seat (anchor, the tier-2 bar's row) | 2 | 33% |
| OpenAI balanced seat (anchor) | 1 | 25% |
| **Gemini reviewer seat (Gemini 4 Hydrogen)** | **1** | **24%** |
| Gemini 4 Argon (anchor, the tier-1 bar's row; retired in 1.26.0) | 1 | 23% |
| Gemini 3.8 Flash (retired, reported beside) | — | 10% |

The tier-2 bar is 28.2% and the tier-1 bar 18.3%. Tier 3 could not be decided:
no live tier-3 row has a measured tier. Each tier-1 row alone as the bar, each
judge alone, and the Opus or Sonnet row alone as the tier-2 bar give tier 1;
with the Sol row alone, or package C alone, the gate fails (the suite does not
separate the tiers there) and the reading says nothing. The tier-0 Claude fast
seat (40%) recalls more than both tier-1 anchors on this suite; the rule reads
tiers by their bars, as it did for argon. The ledger row "gemini_hydrogen tier
measurement (real-review replay, 2026-11-15)" has the numbers and limits.

**The implementation replay.** The same eight accepted findings, prompt and
hidden tests as the 2026-10-15 replay, two runs each, through the shipped maker
seat at high effort, under a read fence whose deny rules cover every other
measurement's reference fixes and every other copy of the router's scripts a
search found (probed on sampled targets before any run, with and without the
model). Anchors are the live writing rows
of 1.25.3; the bars were fixed before any run.

| Seat | Tier | Runs passed |
|---|---|---|
| **Gemini maker seat (Gemini 4 Hydrogen)** | **2 by this replay** | **75% (12 of 16)** |
| Claude senior seat (anchor) | 2 | 69% |
| Sol seat (anchor) | 2 | 63% |
| Claude balanced seat (anchor, with Sol the tier-2 bar's rows) | 2 | 63% |
| Claude fast seat (anchor) | 0 | 56% |
| OpenAI balanced seat (anchor, the tier-1 bar's row) | 1 | 44% |
| OpenAI fast seat (anchor) | 0 | 38% |
| Claude architect seat (tier 3 by assignment, reported beside) | — | 69% |

The tier-2 bar is 57.5% (ten of sixteen) and the tier-1 bar 38.75%. It passed
both runs of every task a tier-2 anchor passed twice and neither run of the two
tasks no anchor passed twice; the four `route_task` tasks alone, the other four
alone and each tier-2 row alone as the bar read the same. It did this without a
shell: the maker seat reads and writes files only, so unlike every anchor it
could not run the tests the prompt asks for.

**The two replays disagree** (review tier 1, implementation tier 2), so by the
rule fixed before either ran nothing moves: the row keeps tier 1, and write
authority is not proposed. A seat that writes moves only when both replays name
the same tier; this one's review recall sits among the tier-1 rows while its
fixes pass like a tier-2 model's. Two limits stand behind the implementation
number: the CLI keeps no record of the maker's tool calls, so isolation rests
on the fence alone, not on an audit of what each session read; and seven of the
eight reference fixes were written by Claude Opus 5.5. The ledger rows
"gemini_hydrogen implementation replay (2026-11-15)" and "gemini_hydrogen tier
measurement (real-review replay, 2026-11-15)" have the numbers.

## The OpenAI reasoning and frontier seats' replays on 2026-11-18

Both OpenAI seats above the balanced one moved to their next generations
(GPT-6.2 Sol and GPT-6.2 Astra), and both rows write, so both replays were run
on both models. One measurement decides two rows here: each row is read against
the live rows of 1.26.0 other than itself, and neither new model is an anchor
for the other. The frontier seat's previous model had judged every review
replay and had never been a subject.

| Replay | GPT-6.2 Sol (tier 2) | GPT-6.2 Astra (tier 3) | Tier-3 row | Other tier-2 rows | Tier-1 rows |
|---|---|---|---|---|---|
| Review recall | 48% (52% as graded) | 56% (59% as graded) | 56% | 52%, 46% | 25%, 24% |
| Implementation pass rate | 63% (69% as graded) | 63% | 69% | 69%, 63% | 44%, 75% |

The Sol seat's previous model scored 33% and 63% on the same two replays.

**The reasoning seat (tier 2) holds.** Its rule is the per-row rule: a raise
needs the suite to separate tier 3 from the other tier-2 rows by ten points and
the model to sit within five of the lowest tier-3 row; a lowering needs the
same separation and the model more than five below the lowest other tier-2
row. On the review replay the separation is met (10.4 points, with a tier-3 bar
that is one row whose own tier is an assignment), the raise bar is 50.9% and
the lowering bar 40.5%: the model's 48.5% holds. Its as-graded 51.5% clears the
raise bar only against the tier-3 row's corrected value; against that row as
graded it holds too. The plan leaves a verdict the two figures do not share
undecided, so the review half counts for nothing. On the implementation replay
the separation is 6.3 points: the suite is not valid between the two tiers, the
verdict was hold before the first run, and the plan said so then. The model's
score there is recorded as a measurement, not as a confirmation of tier 2.

**The frontier seat (tier 3) holds as an assignment.** The method raises or
lowers a row against the tier above it; the top tier has none. The readings are
the plan's preregistered advisory: they could have shown the model below tier
2, which would have gone to the user, and they did not. On the review replay it
is level with the Claude architect seat and above every tier-2 row; on the
implementation replay it is one run above the bar, level with the two lowest
tier-2 rows, and it failed both runs of a task (T05) that both Sol generations
and the architect seat's model solved twice.
No rule reads either observation, and neither is evidence for tier 3.

What stands behind the figures. Twelve of the review replay's 29 accepted
findings come from reviews the Sol seat's previous model wrote, and one of the
two judges is the frontier seat's previous model, of both subjects' family
(the other judge alone gives the same recall for both, and by a rule added
after dispatch and before any grade a verdict that judge alone does not
reproduce would have counted for nothing). The user's shared memory, which
every codex session loads, had grown since the anchors ran: every review
session read files of it, one added line states a finding of the third review
package, and another file states part of one task's fix. Each is scored against
the model where a session read it — the difference between the two figures in
a cell — and the task-fix judgement (both runs of that task) rests on one
reader of the two, as the plan allows. Seven of the eight implementation tasks' reference fixes
were written by the Claude senior seat's model, so the hidden tests encode a
Claude model's reading; the tier-2 rows' own sessions were audited less
strictly than these; and the gemini seat's 75% is a read-only row scored
through a fenced write harness.

The plans fixed the readings, the grading and a full hand read before any
dispatch. The harness's audit and scoring half was finished after dispatch, and
two design-review rounds by other models then tightened it — what counts as a
complete session record, what may void an attempt, how a reader's answer is
checked — all before any review's text was read, judged or hand-read and
before any run was graded. While it was being finished it was run on the
sessions that existed, for their structure only: tool names, call counts,
which model served each, and that each of the eleven review sessions existing
then (of twelve) had read the shared memory, which was therefore known before
the memory rule was applied. The
reviewers were routed with this machine's overlay off, so that neither new
model reviewed its own measurement. One defect of that unfinished harness reached the run: it
mistook a line of tool output for the CLI's banner and re-dispatched two
finished runs. The originals stand; the two extra runs were read and decide
nothing.

Isolation was settled by reading every tool call: 1,058 calls over forty-six
sessions, and every text the CLI injected into them, read in full by two models
that are neither a subject nor of the subjects' family. No session read
answer-bearing material, reached the network or launched another agent. The
ledger rows "openai_reasoning review replay (2026-11-18)", "openai_reasoning
implementation replay (2026-11-18)", "openai_frontier review replay
(2026-11-18)" and "openai_frontier implementation replay (2026-11-18)" have the
numbers.

## Tiers measured on 2026-11-23

The gemini seat's model changed in 1.27.0 (Gemini 4 Hydrogen replaced at the
user's request), so its row had no tier. It was measured by the same review
replay — the same packages, judges and margins, the judges' calibration re-run
first (12 of 12 exact), anchors the live rows of 1.26.1 — read for a row with no
tier yet.

| Seat | Tier | Recall |
|---|---|---|
| Claude senior seat (anchor) | 2 | 52% |
| **Gemini reviewer seat (Gemini 4 Neon)** | **2** | **52%** |
| Sol seat (anchor) | 2 | 48% |
| Claude balanced seat (anchor, the tier-2 bar's row) | 2 | 46% |
| OpenAI balanced seat (anchor) | 1 | 25% |
| Gemini 4 Hydrogen (anchor, the tier-1 bar's row; retired in 1.27.0) | 1 | 24% |
| Claude architect seat, OpenAI frontier seat (tier 3 by assignment, reported beside) | — | 56%, 56% |

The tier-2 bar is 40.5% and the tier-1 bar 19.0%. Tier 3 could not be decided:
no live tier-3 row has a measured tier, and the seat's score beside the two
policy rows' is reported, not read. Each tier-2 row alone and each tier-1 row
alone as the bar, each judge alone (53%, 50%) and package A or B alone give
tier 2; with package C alone the gate fails and the reading says nothing. Two of
the eight executions ended without a parseable review section and were re-run
once, as the plan required; both re-runs reviewed normally. The ledger row
"gemini_neon tier measurement (real-review replay, 2026-11-23)" has the numbers
and limits.

**The implementation replay.** The same eight accepted findings, prompt, hidden
tests and regression sets as the 2026-10-15 replay, two runs each, through the
shipped maker seat at high effort, under Hydrogen's read fence widened to the
newer answer-bearing roots (probed with and without the model on each CLI
version before any run). Anchors are the live writing rows of 1.26.1 and the
Hydrogen row it may replace; the bars were fixed before any run.

| Seat | Tier | Runs passed |
|---|---|---|
| Gemini 4 Hydrogen (anchor, retired in 1.27.0; read-only, scored on 2026-11-15) | 1 | 75% |
| Claude senior seat (anchor) | 2 | 69% |
| Sol seat (anchor) | 2 | 63% |
| Claude balanced seat (anchor, with Sol the tier-2 bar's rows) | 2 | 63% |
| **Gemini maker seat (Gemini 4 Neon)** | **1 by this replay** | **56% (9 of 16)** |
| Claude fast seat (anchor) | 0 | 56% |
| OpenAI balanced seat (anchor, the tier-1 bar's row) | 1 | 44% |
| OpenAI fast seat (anchor) | 0 | 38% |
| Claude architect seat, OpenAI frontier seat (tier 3 by assignment, reported beside) | — | 69%, 63% |

The tier-2 bar is 57.5% (ten of sixteen) and the tier-1 bar 38.75%. It passed
both runs of four tasks, one of a fifth — whose other run passed the hidden tests
and broke three regression tests — and neither run of the other three. Each
tier-2 row alone as the bar and the four `route_task` tasks alone read tier 1;
the other four tasks alone read tier 2. Like Hydrogen it worked without a
shell, so unlike the Claude and OpenAI anchors it could not run the tests the
prompt asks for.
The CLI updated itself between the runs, so the last five ran on a later
version, validated the same way first (six of eleven passed on the first
version, three of five on the second; reported beside, deciding nothing).

**The two replays disagree** (review tier 2, implementation tier 1), so by the
rule fixed before either ran nothing moves: the row keeps tier 2 for the reading
the seat does, and write authority is not proposed. The ledger row "gemini_neon
implementation replay (2026-11-23)" has the numbers and limits.

## The OpenAI frontier seat's replays on 2026-12-14

The frontier seat moved to GPT-6.3 Astra, and the row writes, so both replays
were run on the new model. The row is read against the live rows of 1.27.0
other than itself; its previous model is reported beside and is not an anchor.

| Replay | GPT-6.3 Astra (tier 3) | Tier-3 row | Tier-2 rows | Tier-1 row | Bar |
|---|---|---|---|---|---|
| Review recall | 49% | 56% | 52%, 52%, 48%, 46% | 25% | 40.5% |
| Implementation pass rate | 63% | 69% | 69%, 63%, 63% | 44% | 57.5% |

**The frontier seat (tier 3) holds as an assignment.** The method raises or
lowers a row against the tier above it; the top tier has none. The readings
are the plan's preregistered advisory: they could have shown the model below
tier 2, which would have gone to the user, and they did not. Review recall is
graded by two judges and is the same before and after the memory check; the
other judge alone gives 50%. The implementation rate is ten of sixteen runs:
both runs of five tasks and neither run of three (T01, T05, T06), one run
above the bar.
No rule reads the model's place among the rows, and nothing here is evidence
for tier 3.

Three things qualify the review figure. One package alone reads the other
way: on package A the model recalls 39% against a 45% bar, while B and C alone
read as the whole does; the plan fixed the per-package readings as
sensitivities that decide nothing. The whole-suite bar sits 8.5 points under
the figure. And the bar is not the one the previous model was read against:
it was 28.2% on 2026-11-18, set by the Sol seat's previous model, which has
since been replaced; the suite did not change.

The implementation figure has a qualification of the same kind. Read against
the Claude senior seat's model alone, the strongest of the three writing
tier-2 rows, the model is below: ten of sixteen runs against a bar of 63.75%,
which eleven would clear. The plan fixed that reading too as a sensitivity
that decides nothing.

The previous model scored 56% and 63% on the same two replays on 2026-11-18.
Each pair of figures is two repetitions, taken on different days, CLI versions
and memory stores, and no rule of the method compares a row's new model with
its previous one. The plan forbade reading the pair as better, worse or no
worse before any run, and it is not read here.

On the implementation replay the read-only gemini seat is a tier-2 row that
was scored through a fenced write harness (56%). The method's text does not
say whether such a row sets the bar. The plan took the reading that is harder
for the subject, without it, as the one that decides, and the design review
added that a "below" the other reading does not reproduce would be left
undecided. Both readings agree.

**What the new CLI changed.** The subject ran on Codex CLI 0.177.4, where a
non-interactive session carries the approval policy `on-request`. The design
review of the plans found, and harmless probes with another model confirmed,
that under it a command line made only of prefixes the user has allow-listed
in the CLI's rules file runs outside the sandbox, with no approval request and
nothing in the session record that marks it. In the probes that held in the
read-only and the workspace-write sandbox, for a program named by absolute
path, and for two such commands joined by a semicolon. A line that joined such
a command to a command no rule names (with `&&` or a semicolon), redirected
its output, or wrapped it in `env`, `command` or `sh -c` was sandboxed as a
whole. These are fifteen probes of one CLI version and not a reading of its
source: a shape they did not try is inferred.

The audit of both replays therefore parses the rules file as it stood and
classes every command line that ran. None of the 180 command records of the
review sessions names an allow-listed prefix. Of the 299 of the implementation
sessions none is made only of allow-listed prefixes. 34 hold one, each a
directory created inside the workspace in a line with commands that no rule
names (test runs, inline scripts, file reads), the shapes the probes found
sandboxed. Another 86 calls left no command record of their own: polls, calls
that ran no command, calls whose command finished later and was recorded
between calls, and commands the sandbox refused. The text of three of them
names an allow-listed prefix, which points a reader at the call and is no
record that anything ran; the readers passed the three sessions. The router's own codex
recipes do not yet pass the flag that switches the rules file off; that is a
follow-up and no part of this release.

What stands behind the figures. Twelve of the review replay's 29 accepted
findings come from reviews an earlier Sol model wrote. One of the two judges
is an Astra model two generations back in the subject's own line, and it ran
as a session of the same CLI under the same rules file: its sessions were not
kept or audited, and only its working directory was checked, empty before and
after each grade (the other judge alone gives the same reading). The two
models that read every tool call are the models of two tier-2 rows, one of
them the row that sets the review bar, and the model held in reserve as a
third reader is the tier-1 row's. Seven of the eight implementation tasks'
reference fixes were written by the Claude senior seat's model, so the hidden
tests encode a Claude model's reading. And the rows the figures are read
against were audited less strictly when they were measured: two of the review
replay's four tier-2 rows not at all, and two of the implementation replay's
three by a pattern scan whose flags were read by hand.

The plans fixed the readings, the grading and a full hand read before any
dispatch. Two design-review rounds by other models followed. The first ran
while the last implementation runs were finishing. Three of its first five
probes overlapped those runs and two began after the last had ended; the
probes ran another model in directories made for them. Every change the two rounds caused was written after every
session had ended and before any review's text was read, judged or hand-read
and before any run was graded. They produced the rule classification above,
moved the judges out of the directories a codex session may write, pinned
every implementation workspace by hash before grading, and closed a path by
which one judge's score could have been printed while a grade was missing. One
change is a reading rule, the undecided case between the two implementation
bars described above; it did not come into play. The
reviewers were routed with this machine's overlay off, so that the new model
did not review its own measurement. One defect reached the first audit: the
new CLI prints lines before its banner, and the audit read no session at all
until it skipped exactly those lines.

Isolation was settled by reading every tool call: 607 calls over twenty-two
sessions, and every text the CLI injected into them, read in full by two
models that are neither the subject nor of its family. No session read
answer-bearing material, reached the network or launched another agent. In one
implementation session the code under test read the router's own default state
directory when it loaded its configuration; one of the two readers listed the
read and both passed the session. The
ledger rows "openai_frontier review replay (2026-12-14)" and "openai_frontier
implementation replay (2026-12-14)" have the numbers.

## The Claude senior and balanced seats' replays on 2026-12-23

The Claude senior seat moved to Claude Opus 5.6 and the balanced seat to
Claude Sonnet 5.6. Both rows write, so both replays were run on both models.
Each row is read against the live rows of 1.27.1 other than itself; its
previous model is reported beside and is not an anchor.

| Replay | Model (tier 2) | Score | Tier-3 rows | Other tier-2 rows | Tier-1 row | Bar |
|---|---|---|---|---|---|---|
| Review recall | Claude Opus 5.6 | 48% | 56%, 49% | 52%, 48%, 46% | 25% | 40.5% |
| Review recall | Claude Sonnet 5.6 | 45% | 56%, 49% | 52%, 52%, 48% | 25% | 43.5% |
| Implementation pass rate | Claude Opus 5.6 | 63% | 69%, 63% | 63%, 63% | 44% | 57.5% |
| Implementation pass rate | Claude Sonnet 5.6 | 69% | 69%, 63% | 69%, 63% | 44% | 57.5% |

**Tier 2 holds for both rows, by a gate and not by these scores.** The method
raises or lowers a tier-2 row only where the tier-3 rows stand clearly above
the tier-2 ones. On the published figures they do not, on either suite, so the
verdict was "hold" before the first run whatever the models scored. The plan
said so in advance. One question was open: does a model fall below the weakest
other tier-2 row by more than the margin? A yes on either replay would have
put that seat's move to the user as a question. Both models read no on both.
That is compatible with tier 2 and with tier 3, and does not measure either.

**Claude Sonnet 5.6's review figure is close to its bar.** It is below the
weakest other tier-2 row's 48%, within the five-point margin, and 1.3 points
above the bar: less than one finding of one review. Three readings the plan
had fixed as deciding nothing put it below: against Claude Opus 5.5 alone,
against Gemini 4 Neon alone, and with GPT-6.2 Sol's figure as it stood before
its own memory correction. Claude Opus 5.6's implementation figure is ten of
sixteen runs, and nine would be below the bar; Claude Sonnet 5.6's is eleven.

**One review counts in the version that was run again.** The supervisor
refused Claude Sonnet 5.6's first review of package B, because the prose of
one finding quotes a verdict and the supervisor accepts one verdict per
review, wherever it stands. The harness ran that review once more and graded
the second, as it has done since the first replay of this suite. The plan's
words re-run only a session that left no review, and this one had left a whole
one. That was noticed after the scores were known. So a rule was written
first, and then the same two judges graded the refused review: it finds six of
nine where the second found three. With it in place the model recalls 50%. The
five readings that decide say the same as before, and the three above that put
the model below its bar would then put it above. The published figure stays
the lower one.

**Memory.** The sessions that reviewed package C opened a file of the user's
shared memory that states one of its accepted findings. That finding is
counted as not found for all four; as graded the figures are 48% and 48%. No
implementation session read the store.

**The previous models.** Claude Opus 5.5 scored 52% and 69% on the two replays
in October 2026, and Claude Sonnet 5.5 46% and 63%. Each pair of figures is
two repetitions, taken on different days, CLI versions and memory stores. The
plan forbade reading them, or the two new models against each other, as
better, worse or no worse, and they are not read here.

**What stands behind the figures.** The session that wrote the plans and the
harness, and this text, runs on Claude Opus 5.6, one of the two measured
models; it graded nothing. The provider gives both models a training cutoff of
October 2026, the month in which much of the reviewed code and its fixes
became public. Having seen them may raise a score or mislead a reviewer; the
direction is unknown and nothing here detects it. Nineteen of the 29 accepted
review findings come from reviews by Claude Fable 5.1, which is also one of
the two judges (the other judge alone gives 48% and 45%). Seven of the eight
reference fixes were written by Claude Opus 5.5 and the eighth by the model
before it, which favours the Claude rows, both measured models included. The
two models that read every tool call, Claude Fable 5.2 and GPT-6.2 Sol, are
the models of rows these are compared with. And two of the tier-2 rows were
not audited at all when the review replay measured them, and only by a pattern
scan when the implementation replay did.

**One run is not counted.** The day before the measurement, a test of its
harness started one Claude Opus 5.6 session on a fix task by mistake. It ran
for 3 minutes 14 seconds, was cancelled and was not graded. The task was run
afresh and needed no further run, so counting the mistake would give the same
score.

Isolation was settled by reading every tool call: 1,558 calls over forty-five
sessions, and every text the CLI injected into them, read by the two models
named above; of an edit, the listing gives the new text and only the length of
the old. Apart from the shared-memory file above, no session opened a source
that holds the answers, and none reached the network or launched another
agent. The ledger rows "claude_senior review replay (2026-12-23)",
"claude_senior implementation replay (2026-12-23)" and the two of the same
names for `claude_worker_balanced` hold the numbers.
