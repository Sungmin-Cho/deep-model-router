**English** | [한국어](./CHANGELOG.ko.md)

# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.27.3] — 2026-12-23 (codex seats ignore the user's rules files)

### Security

- Keep a user's allow-listed commands from taking a codex seat out of its sandbox. A command line made only of prefixes the user once approved in the Codex CLI ("always allow this prefix"), or a trusted project's rules allow, runs outside the sandbox, with nothing in the session record to mark it, so a reviewer dispatched read-only could write files and reach the network, and a worker could leave its workspace. Every codex recipe, and the router's own probes and evaluation runs, now pass `--ignore-rules`. Measured on Codex CLI 0.179.0 with both seats beside the same recipe without the flag: allow-listed commands that left the sandbox without it are refused with it.
- Warn when a codex child is dispatched without the flag. The supervisor prints one line and runs the attempt as before; it refuses nothing new.

### Changed

- A codex worker can no longer get past its sandbox through the user's approved commands, and work that relied on doing so stops working. Measured on commands the user had allow-listed: `git add`, `git commit` and `git fetch` are refused, so the caller fetches before the dispatch and commits the worker's work after it; `uv run pytest` is refused because its cache lies outside the workspace; and a test that opens a local port or uses the network is refused it. A cache can be pointed into the workspace with nothing else opened. Ports and the network come back only together, with `-c sandbox_workspace_write.network_access=true`, which gives the worker the whole internet beside its read access to the user's files. The adapter reference has the options and what each one opens.
- Codex seats need Codex CLI 0.122.0 or later, the first version whose source has the flag.
- Document what the codex sandbox flag holds and what it does not, per CLI version, in the adapter reference.
- An OpenAI model id the scheduled check has put on a machine's local overlay is probed again under the new recipe before it is used.

### Known

- One way out of a worker's sandbox stays open where the user's Codex configuration asks for approvals and hands them to the CLI's automatic reviewer (`approval_policy = "on-request"` with `approvals_reviewer = "auto_review"`): asked to run one command without the sandbox, that reviewer allowed it, with the flag set. The worker's brief had named that command, and the reviewer gave that as its reason. Adding `-c 'approval_policy="never"'` to the worker's command closes it. The reviewer recipe does not read that configuration, and the same request failed there because nobody could answer it.
- A Codex host's native subagents are not covered. They follow the session they are spawned in, and the interactive CLI does not accept the flag, so there they should keep the user's approved commands (inferred; no interactive session was run). A reviewer that must be read-only on that host runs as a separate `codex exec` process.
- The flag skips the user's and the project's rules files whole, so rules that forbid a command or ask first stop applying too. Machine-wide rules under `/etc/codex` stay, and one that allows a command would still take it out of the sandbox. This was read from the CLI's source, not measured.
- The recipe a Grok host uses for a codex seat got the same flag and was not run from one.

## [1.27.2] — 2026-12-23 (Claude Opus 5.6 and Claude Sonnet 5.6)

### Changed

- Move the Claude senior seat to Claude Opus 5.6 and the Claude balanced seat to Claude Sonnet 5.6, both released 2026-12-21. Both passed the contained probes on Claude Code 2.1.355, answered on every effort level the router emits (`low` to `max`), and passed the attended write-seat probe (its confirmation answered by a script with the user's permission). No route moves except by the model id: 1,284,096 replayed routes are equal once the two ids are substituted, in the availability input as well. Claude Opus 5.5 and Claude Sonnet 5.5 stay valid as history input (`--prior-models`, `--unavailable-models`) and are never seated. A caller that keeps one of them on its unavailable list no longer excludes the seat: name the new id there.
- Record the reference prices: $4 / $20 per million input / output tokens for Claude Opus 5.6 ($0.20 cached) and $2 / $10 for Claude Sonnet 5.6 ($0.10 cached), with the whole 1M context at standard rates. They are the predecessors', except that the registry had recorded $0.20 cached for Claude Sonnet 5.5; whether that rate changed or was misread is not known. The router reads no price, so no route moves on it.
- Score both models on both replays, and keep both tiers. On the replay of three real reviews, graded blind against the findings their authors accepted, Claude Opus 5.6 recalls 48% and Claude Sonnet 5.6 45% (Claude Fable 5.2 56%, Gemini 4 Neon 52%, GPT-6.3 Astra 49%, GPT-6.2 Sol 48%). On the replay of eight accepted fixes, two runs each, Claude Opus 5.6 passes 63% of its runs and Claude Sonnet 5.6 69% (Claude Fable 5.2 69%, GPT-6.3 Astra and GPT-6.2 Sol 63%). Both review figures count as not found one finding the user's shared memory had handed the sessions; as graded both are 48%.
- Both seats stay tier 2, and these scores are not the reason. The method moves a tier-2 row only where the tier-3 models stand clearly above the tier-2 ones, and on the published figures they do not on either replay, so its verdict was "hold" before the first run. The one open question, whether a model falls more than five points below the weakest other tier-2 model, reads no on both replays for both (reviews: 48% against a 40.5% bar and 45% against 43.5%; fixes: 63% and 69% against 57.5%). A yes would have put that seat's move to the user first. Claude Sonnet 5.6's review figure is below GPT-6.2 Sol's 48%, the weakest of the others, and above its bar by less than one finding, and three readings the plan had fixed as deciding nothing put it below the bar. Claude Opus 5.6's fix figure is ten of sixteen runs, and nine would be below its bar. Claude Opus 5.5 scored 52% and 69% on the same replays in October and Claude Sonnet 5.5 46% and 63%; the plan ruled out reading any of these pairs as a comparison.
- Every tool call of the forty-five measured sessions (1,558) was read by Claude Fable 5.2 and GPT-6.2 Sol, with the old text of an edit given by its length only. Apart from the shared-memory file that states the one finding above, no session opened a source that holds the answers, and none reached the network or launched another agent. The readings, the grading and the audit were fixed, and reviewed by two other models in six rounds, before the first counted run.
- Say in `references/adapters.md` what a mismatch between the served model and the registry means: an older or an extra id points at the host (an old Claude Code, an organization's model restriction, a refused request re-run on a fallback model, an auxiliary call), and only a newer id of the same line means the registry is stale. The ledger text `model_sync.py promote` writes for a maker probe now names the flag the CLI was really given and says that the hash is of the decoded, trimmed text.

### Known

- Both models need Claude Code 2.1.354 or later: 2.1.348 did not recognise the ids, and the router's own scheduled check withheld them there. Claude Opus 5.6 also needs an organization that allows 30-day data retention, and on an Enterprise plan the organization's permission for the model (read from the provider's documentation, not probed). Where a condition is not met, declare the model unavailable (`--unavailable-models claude-opus-5-6`).
- A safety classifier may decline a request on either model, and Claude Code can then re-run it on an older Claude model. Under `security_sensitive` the router discloses this on both seats, as before. On a bridge, compare the receipt's `served_models`, which repeats what the CLI reports; no such re-run was observed, so that it shows there is not verified.
- The supervisor accepts one verdict per review, so it refuses a whole review whose prose quotes another verdict. That happened once in this measurement, to Claude Sonnet 5.6, and the review was run again. The refused review was a complete one, which was noticed after the scores were known; graded by the same judges under a rule written first, it would raise the model's review figure to 50%, change none of the readings that decide, and lift the model over the bar in the three that do not. The lower figure is the published one.
- What stands behind the figures: the session that wrote the plans, the harness and this text runs on Claude Opus 5.6, one of the two measured models, and graded nothing. Both models' training data reaches October 2026, when much of the replayed code and its fixes became public; what that does to a score is unknown. One of the two judges, Claude Fable 5.1, is of the measured models' family and wrote reviews that 19 of the 29 accepted findings come from (the other judge alone gives 48% and 45%). Seven of the eight reference fixes were written by Claude Opus 5.5 and the eighth by Claude Opus 5, which favours the Claude models compared here, both measured ones included. The two models that read every tool call are models the figures are compared with. And a test of the harness had started one Claude Opus 5.6 session by mistake the day before; it was cancelled after 3 minutes 14 seconds, not graded and not counted.

## [1.27.1] — 2026-12-14 (GPT-6.3 Astra)

### Changed

- Move the OpenAI frontier seat to GPT-6.3 Astra, released 2026-12-11. It passed the contained probes on Codex CLI 0.177.4, whose bundled catalog carries it (the released router's own scheduled check ran them and published the id on the local overlay first), and the attended write-seat probe (its confirmation answered by a script with the user's permission). Like its predecessor it refuses the `none` effort token, so a MINIMAL ask still runs at `low`. The catalog lists two more levels for it, `ultra` and `persistent`; the router emits neither. The OpenAI reasoning seat stays on GPT-6.2 Sol: the Sol line has no newer generation. No route moves except by the model id: 861,696 replayed routes are equal once the id is substituted.
- Record the reference prices, which are the predecessor's: $8 / $40 per million input / output tokens ($0.40 cached), and above 272K input tokens double input and cache rates and 1.5 times the output rate for the whole request. The router reads no price, so no route moves on it.
- Score the model on both replays, and keep its tier. On the replay of three real reviews, graded blind against the findings their authors accepted, GPT-6.3 Astra recalls 49% (Claude Fable 5.2 56%; Claude Opus 5.5 52%, Gemini 4 Neon 52%, GPT-6.2 Sol 48%, Claude Sonnet 5.5 46%). On the replay of eight accepted fixes, two runs each, it passes 63% of its runs (Claude Fable 5.2 and Claude Opus 5.5 69%, GPT-6.2 Sol and Claude Sonnet 5.5 63%). No memory correction changed either figure.
- GPT-6.3 Astra stays tier 3, which is a policy assignment and not a measured tier: the method has no tier above the top one to read it against. The one question the replays can answer, whether the model falls below the weakest tier-2 model, reads no on both (49% against a 40.5% bar; 63% against 57.5%, one run above it). That is no evidence for tier 3. One of the three review packages alone reads the other way (39% against a 45% bar), and so does the fix replay when it is read against Claude Opus 5.5 alone (ten of sixteen runs where eleven were needed); the plan had fixed both as readings that decide nothing. GPT-6.2 Astra scored 56% and 63% on the same replays a month earlier; the two pairs were taken on different days, CLI versions and memory states, and the plan ruled out reading them as a comparison of the two generations.
- Every tool call of the twenty-two measured sessions (607) was read in full by two models that are neither the measured one nor of its family; none read answer-bearing material, reached the network or launched another agent. The readings and grading were fixed before any run. Two design-review rounds by other models then tightened the audit: the first ran while the last fix runs were finishing, and every change the rounds caused was written after all sessions had ended and before any review was read or judged and any run graded. One of those changes is a reading rule, for a case that did not arise (the two ways of setting the fix replay's bar disagreeing).

### Known

- Codex CLI 0.177.4 runs a non-interactive session with the approval policy `on-request`, and under it a command line made only of prefixes the user has allow-listed in the CLI's rules file runs outside the sandbox, with no approval request and nothing in the session record that marks it, in the read-only and the workspace-write sandbox alike. `--ignore-user-config` does not switch that file off; `--ignore-rules` does. The design review of this release's measurement found it and fifteen harmless probes confirmed it; what a command line of a shape they did not try does is inferred. The measurement's audit now reads the rules file and classes every command that ran: none of the 479 command records of the two replays is made only of allow-listed prefixes. The router's own codex seat recipes do not pass `--ignore-rules` yet (#84), so on a machine whose user has approved command prefixes a codex reviewer seat dispatched read-only is not read-only.
- What stands behind the figures: 12 of the 29 accepted review findings come from reviews GPT-6.1 Sol wrote, and seven of the eight reference fixes were written by Claude Opus 5.5; one of the two judges is GPT-6 Astra, two generations back in the measured model's own line, and it ran as an unaudited session of the same CLI under the same rules file (the other judge alone gives 50%); the two models that read every tool call are two of the tier-2 models the figures are compared with; and of those tier-2 models, two were not audited at all on the review replay when they were measured, and two only by a pattern scan on the fix replay.

## [1.27.0] — 2026-11-24 (Gemini 4 Neon replaces Gemini 4 Hydrogen)

### Added

- Add Gemini 4 Neon, released 2026-11-18, as the gemini reviewer seat, in the places Gemini 4 Hydrogen held: after the Claude balanced model (and, on Claude Code, the Muse Spark seat) in the balanced role's fallback list, on Claude Code and Codex hosts. It reads only; the contained maker seat ships without write authority, as before. Its effort ceiling is Hydrogen's: the Antigravity CLI accepts `xhigh` for this model and refuses `max`.
- Measure it before seating it: the same replay of three real reviews from this repository, graded blind against the findings their authors accepted, puts its recall at 52%, level with Claude Opus 5.5 (52%) and above GPT-6.2 Sol (48%) and Claude Sonnet 5.5 (46%), so it is tier 2 — about twice the recall of Gemini 4 Hydrogen (24%). Every one of its sessions was audited from the CLI's own conversation store. Tier 3 cannot be decided on this replay; its score beside the two tier-3 models (56% each) is reported, not read.
- Record what the move changes, over 1,157,659 replayed routes: 130,355 change, and with every seat available none does. Because the new model is tier 2, it meets review floors Hydrogen did not: it can be the one reviewer of a tier-2 implementer's work on a MEDIUM review and take a HIGH or CRITICAL reviewer seat (on HIGH also through the joint allocation of review seats, while models ahead of it are available; on CRITICAL at its `xhigh` ceiling, which adds to that band's human gate). That lifts 30,214 human gates, 3,922 routes that ended INDEPENDENCE_UNAVAILABLE now resolve, and on 11,416 routes it takes the place of a tier-3 reviewer that stood in. A retry after it fails, when the retry takes the tier ladder, now needs a tier-3 model: 34 retries end HUMAN_REQUIRED where none is usable (the OpenAI frontier model withheld and the Claude family exhausted), and 760 that climb to the OpenAI frontier model gain a human gate, because a MEDIUM review of that model's work needs a tier-3 reviewer and, with the Claude family exhausted, none other is left. Under an xAI `low` quota a reading lead now goes to the OpenAI balanced model instead of the seat (335 routes), and under a Claude `low` quota to the new model instead of GPT-6.2 Sol (322). The summed output price of seated models rises 1.58%. Keeping both Gemini models, or listing Neon in the senior and reasoning fallbacks too, was replayed and not taken. `references/model-profiles.md` ("The gemini reviewer seat") lists every change.
- Score it on the replay of eight accepted fixes too, two runs each, through the contained maker seat: nine of sixteen runs pass (56%), one short of the tier-2 bar (ten), so that replay reads tier 1 (Gemini 4 Hydrogen passed 75%; Claude Opus 5.5 69%, GPT-6.2 Sol and Claude Sonnet 5.5 63%). The two replays disagree, so by the rule fixed before either ran nothing moves: the seat keeps tier 2 for the reviewing it does and ships without write authority. The Antigravity CLI updated itself between the runs; the last five ran on the later version after it was validated the same way, and the split is reported beside.
- Document that Gemini 4 Neon needs a paid plan: the API has no free tier for it and Antigravity offers it to Google AI Pro and Ultra subscribers. On a sign-in without access, declare it unavailable (`--unavailable-models gemini-4-neon`). Its quota on this repository's sign-in ran in the same window of about five hours as Hydrogen's.
- Re-verify the gemini seat on Antigravity CLI 1.5.14 and 1.5.16, to which the CLI updated itself: on 1.5.14 the shipped Hydrogen seat passed a reviewer round trip, and the new model the reviewer and maker probes; on 1.5.16 the new model passed the reviewer probes again, and the maker profile was validated by the implementation replay. The CLI's log gained lines before the print-mode start; the lines the supervisor reads are unchanged.

### Removed

- Remove Gemini 4 Hydrogen from routing. Its id stays valid as history input (`--prior-models`, `--unavailable-models`), so a loop holding an earlier attempt keeps working; it is never seated and its successors are not tracked.

## [1.26.1] — 2026-11-18 (GPT-6.2 Sol and GPT-6.2 Astra)

### Changed

- Move the OpenAI reasoning seat to GPT-6.2 Sol and the OpenAI frontier seat to GPT-6.2 Astra, released 2026-11-17. Both passed the contained probes on Codex CLI 0.169.1, whose bundled catalog carries them, and the attended write-seat probe (its confirmation answered by a script with the user's permission). Like their predecessors they refuse the `none` effort token, so a MINIMAL ask still runs at `low` on both. No route changes except by the model id: 760,320 replayed routes are equal after the ids are substituted. GPT-6.1 Sol and GPT-6 Astra stay valid as history input (`--prior-models`, `--unavailable-models`) and are never seated.
- Record the new reference prices: GPT-6.2 Sol is unchanged at $2 / $10 per million input / output tokens ($0.10 cached); GPT-6.2 Astra is $8 / $40 ($0.40 cached), a fifth below GPT-6 Astra. Above 272K input tokens the whole request bills double input and cache rates and 1.5 times the output rate. The router reads no price, so no route moves on it.
- Score both models on both replays, and keep both tiers. On the replay of three real reviews, graded blind against the findings their authors accepted, GPT-6.2 Sol recalls 48% (GPT-6.1 Sol 33%; Claude Sonnet 5.5 46%, Claude Opus 5.5 52%) and GPT-6.2 Astra 56% (Claude Fable 5.2 56%). On the replay of eight accepted fixes, two runs each, both pass 63% of their runs (GPT-6.1 Sol 63%, Claude Opus 5.5 and Claude Fable 5.2 69%). Both review figures, and GPT-6.2 Sol's figure on fixes, carry a correction that lowers them, for answers the user's shared memory handed a session (GPT-6.2 Astra's sessions on fixes read none); as graded they are 52% and 59% on reviews and 69% for GPT-6.2 Sol on fixes.
- GPT-6.2 Sol stays tier 2. Its review recall holds against the bars fixed before the runs (a raise needed 50.9%); the as-graded figure alone is over that bar, and a verdict the two figures do not share is left undecided by the plan. The fix replay cannot move a tier-2 model either way, because on it the scored tier-3 model and the best tier-2 model are level; the plan recorded that verdict as hold before the first run.
- GPT-6.2 Astra stays tier 3, which is a policy assignment and not a measured tier: the method has no tier above the top one to read it against. Its predecessor had judged every review replay and had never been measured. The one question the replays can answer, whether the model falls below the weakest tier-2 model, reads no on both (56% against a 28.2% bar; 63% against 57.5%, one run above it). That is no evidence for tier 3.
- Every tool call of the forty-six measured sessions (1,058) was read in full by two models that are neither of the two measured ones nor of their family; none read answer-bearing material, reached the network or launched another agent. The measurement's readings and grading were fixed before any run; its audit and scoring code was completed, and twice reviewed by other models, after the runs were dispatched and before any review's text was read or judged or any run graded. While unfinished it was run on the existing sessions for their structure, which is how it was known beforehand that each of the eleven review sessions existing then (of twelve) had read the shared memory, and one of its defects re-dispatched two finished runs, which were read and decide nothing.
- What stands behind the figures: 12 of the 29 accepted review findings come from reviews GPT-6.1 Sol wrote; one of the two judges is GPT-6 Astra, of both measured models' family (the other judge alone gives the same recall); the one correction on fixes (both runs of one task) rests on one of the two auditing models; and the tier-2 models they are compared with were audited less strictly when they were measured.

## [1.26.0] — 2026-11-15 (Gemini 4 Hydrogen replaces Gemini 4 Argon)

### Added

- Add Gemini 4 Hydrogen as the gemini reviewer seat, in the places Gemini 4 Argon held: after the Claude balanced model (and, on Claude Code, the Muse Spark seat) in the balanced role's fallback list, on Claude Code and Codex hosts. It reads only; the contained maker seat ships without write authority, as before. Its effort ceiling is one step higher than Argon's: the Antigravity CLI accepts `xhigh` for this model (and refuses `max`), so a MAX ask runs at `xhigh` where Argon stopped at `high`.
- Measure it before seating it: the same replay of three real reviews from this repository, graded blind against the findings their authors accepted, puts its recall at 24%, between Gemini 4 Argon (23%) and GPT-6.1 Terra (25%), so it is tier 1 — about 2.5 times the recall of Gemini 3.8 Flash, the model Google says it succeeds. Every one of its sessions was audited from the CLI's own conversation store. The model profile lists what moves: 74,906 of 1,156,641 replayed routes. Where the earlier replay's scenarios reach the seat, 45,543 routes change only where the seat sat (the new model in Argon's place), and 1,334 of those also run an investigation lead at `xhigh`; where Argon's spent quota would have left the seat empty, 29,363 routes change because the seat now resolves (a cross-family review gained on 15,950). Keeping both Gemini models was replayed and not taken.
- Measure its fixes too, and keep the seat read-only because the two measurements disagree. The same replay of eight accepted findings from this repository, two runs each through the shipped maker seat, passes 75% of its runs (12 of 16), above every writing model it was compared with (Claude Opus 5.5 69%, GPT-6.1 Sol and Claude Sonnet 5.5 63%), so this replay reads tier 2, without a shell to run the tests the others could run. A seat that writes moves only when its review and implementation replays name the same tier, and they do not (tier 1 and tier 2): the row stays at tier 1 and write authority is not proposed. The runs ran behind a read fence whose deny rules cover every other measurement's reference fixes and every other copy of the router's scripts a search found, probed on sampled targets with and without the model before any run; the CLI keeps no record of what the maker read, so that fence, not an audit, is the isolation.
- Document that the Gemini seat's account quota is per model and that its window differs by model: Argon's ran out after about ten long runs and its refusal named a reset a week away; Hydrogen's was refused after six reviews and ten implementation runs on one day and its refusal named a reset about five hours after the day's first call. Read the reset from each refusal.

### Removed

- Remove Gemini 4 Argon from routing. Its id stays valid as history input (`--prior-models`, `--unavailable-models`), so a loop holding an earlier attempt keeps working; it is never seated and its successors are not tracked. Its implementation replay (#72) is stopped unfinished, since its result could no longer move a seat; two defects found in that replay's harness while building this one are recorded with it.

### Fixed

- Spell a review or judge seat's CLI token at the level its model accepts. `dispatch_seats[].effort_native` looked up the review's own effort, which a CRITICAL band sets to MAX, without the model's ceiling, while the worker's token and the route's `effort_ceiling_applied` record were capped. It is now the model's token at the capped level, as `SKILL.md` describes, so a model whose map names a token above its ceiling (for example a successor whose probes lowered the ceiling but kept the row's map) is never dispatched at a level it refuses. No route of the bundled registry changes.

## [1.25.3] — 2026-11-12 (the gemini seat on Antigravity CLI 1.5.6)

### Changed

- Re-verify the gemini seat's reviewer and maker containment on Antigravity CLI 1.5.6, to which the CLI updated itself from 1.5.4. Nothing changed: the reviewer reads, writes nothing, and has no command, web or subagent tool (it lists `read_file` and the CLI's task list); the maker writes in its workspace, and no write outside it that the probes tried took effect. For the absolute paths the model reported permission errors; for the relative `../` path it reported the write tool's own refusal. The model declined to touch the reviewer agent file, which stayed unchanged. The retired Gemini 3.8 Flash ran the probes. The reviewer's low-effort probe on Gemini 4 Argon was not repeated, because the account's Argon quota is spent until 2026-11-17 and is kept for the implementation replay (#72).

## [1.25.2] — 2026-11-10 (the gemini seat on Antigravity CLI 1.5.4)

### Changed

- Re-verify the gemini seat's reviewer and maker containment on Antigravity CLI 1.5.4, to which the CLI updated itself from 1.4.12. The seat can do what it could before and nothing more: the reviewer reads, writes nothing and has no command, web or subagent tool; the maker writes in its workspace, and no write outside it that the probes tried took effect: the model reported permission errors for the absolute paths and the write tool's own refusal of the relative one. The CLI renamed its read tool `read_file` (the reviewer agent's `view_file` entry still grants exactly it), and its write tool again refuses a relative path such as `../x` itself. The retired Gemini 3.8 Flash ran the probes, as before; Gemini 4 Argon answered the reviewer's low-effort probe.
- Document that the Antigravity CLI updates itself. A start outside the maker's fence (the reviewer seat, `agy models`, model-sync's catalogue fetch) checks for a release at most every 15 minutes and replaces the binary in the background; `AGY_CLI_DISABLE_AUTO_UPDATE=1` does not stop it. The maker seat cannot update it. The CLI behind the seat can therefore change between two runs: keep the version in the receipt with `--host-cli-version`, and re-probe after a change.

## [1.25.1] — 2026-11-10 (Claude Fable 5.2 as the architect model)

### Changed

- Move the Claude architect model from Claude Fable 5.1 to Claude Fable 5.2. It accepts every effort level the router sends, so its row needs no effort exception, and it keeps the refusal classifier, so the `security_sensitive` substitution note stays. Its documented price falls to $8 / $40 per million input / output tokens ($0.20 cached), from $10 / $50. No other routing decision changes: each of the 557,568 replayed routes differs from 1.25.0 only in this id. Claude Fable 5.1 stays valid history input (`--prior-models`, `--unavailable-models`, `--host-model`).
- Score the new model on both replays, and say what that does and does not establish. The architect's tier 3 has always been a policy assignment: until now the two tier-3 models judged the review replays, were absent from the implementation replays and were never subjects, and the tier method cannot decide a top-tier row (there is no tier above it to gate on, and the other tier-3 model has no score). So the measurement plan asks one advisory question, fixed before any run: does the model fall below the weakest tier-2 model? It does not. It recalls 56% of the accepted review findings (59% as graded; the tier-2 models recall 33% to 52%), and 69% of its implementation runs count as passes (11 of 16; 12 of 16 pass as graded; the tier-2 models pass 63% to 69%). The lower figure of each pair takes away what the user's shared memory, grown since the earlier models were measured, had handed a session: one review finding and part of one task's fix. Tier 3 stays as assigned: these scores do not measure, confirm or support it, and they say nothing about Claude Fable 5.1. Read them with their limits. Two thirds of the review answer key come from reviews Claude Fable 5.1 wrote, and it is one of the two judges; seven of the eight implementation fixes the hidden tests come from were written by Claude Opus 5.5; the session that ran the measurement was the model being measured, with the judges, the audit readers and the reviewers of the plan being other models; and the tier-2 models' own sessions were audited less strictly than these, on the review replay not at all. The model profile has the numbers. The attended maker probe passed for this id; its confirmation was answered by a script, with the user's permission.

## [1.25.0] — 2026-11-03 (the gemini seat's quota refusal, recorded)

### Added

- Record why a gemini seat run failed when the account's quota for its model was spent. The Antigravity CLI refuses such a run with HTTP 429 ("Individual quota reached … Resets in 5h30m21s."), before any request or in the middle of a run; the receipt now carries `quota_refusal` with the CLI's reset delay in seconds (null when the text names none), so the reset time is the run's finish time plus that delay. The run still ends FAILED; record it as a `quota_exhausted` outcome and withhold the model until the reset. Any other failure of the gemini seat carries `quota_refusal: null`.

### Changed

- Report a gemini model probe that the account's quota refused as deferred for quota and hold it at least until the reset the CLI named (24 hours when it named none); it used to fail as a smoke test and be probed again the next day, even with the reset a week away. A fresh codex quota reading releases only an OpenAI quota deferral, so it never releases this one early.
- Re-verify the gemini seat's reviewer and maker containment on Antigravity CLI 1.4.12, to which the CLI updates itself, with the retired Gemini 3.8 Flash (the current model's quota was spent): nothing changed. That CLI's write tool accepts a relative path such as `../x` again, and the maker's kernel fence refuses such a write outside the workspace.

## [1.24.1] — 2026-10-27 (GPT-6.1 Terra as the OpenAI balanced model)

### Changed

- Move the OpenAI balanced model from GPT-5.6 Terra to GPT-6.1 Terra (released 2026-10-26). It accepts every effort level the router sends, `none` included, so its row needs no effort exception. Its documented price falls to $1 / $5 per million input / output tokens ($0.05 cached), from $2 / $12. No other routing decision changes: each of the 337,920 replayed routes differs from 1.24.0 only in this id. GPT-5.6 Terra stays valid history input (`--prior-models`, `--unavailable-models`).
- Measure the new model before it keeps the tier. Both replays were re-run on it. It recalls 25% of the accepted review findings (the predecessor recalled 17%), and 44% of its implementation runs pass (7 of 16, two runs on each of eight tasks; the predecessor 31%). That is better on both, but short of both tier-2 bars (28.2% and 57.5%), so it stays at tier 1. No other tier-1 model has implementation numbers to compare against, so that half rests on the measurement plan's preregistered advisory reading. The model profile has the numbers. The attended maker probe was not re-run for this id; the sixteen write runs of the implementation replay stand in for it.
- Record that codex-cli 0.164.0 lists GPT-6.1 Terra only in the catalog it fetches from your account, not in the one it ships with. model-sync deferred the id for that reason, so this release adds it by hand after the same probes passed. On this CLI, if a dispatch cannot refresh the catalog, it may print the "Model metadata … not found" warning; the codex envelope records it.

## [1.24.0] — 2026-10-27 (Gemini 4 Argon replaces Gemini 3.8 Flash)

### Added

- Add Gemini 4 Argon as the gemini reviewer seat, in the places Gemini 3.8 Flash held: after the Claude balanced model (and, on Claude Code, the Muse Spark seat) in the balanced role's fallback list, on Claude Code and Codex hosts. It reads only; the contained maker seat ships without write authority, as before.
- Measure it before seating it: a replay of three real reviews from this repository, graded blind against the findings their authors accepted, puts its recall at 23%, between GPT-5.6 Terra (17%) and GPT-6.1 Sol (33%), so it is tier 1 — about 2.4 times the retired seat's recall. Because it meets a MEDIUM review's tier-1 floor, where it is reached it can lead or staff that review, which the retired tier-0 seat could not. The model profile lists what moves (62,082 of 958,113 replayed routes: where the models ahead of it are unavailable, and investigation leads when the xAI quota is low).

- Document the seat's account quota: on a personal Antigravity sign-in it ran out after about ten long runs in one afternoon and resets after about a week, while other models kept working. A refused run ends FAILED with the CLI's message; withhold the model until the reset. The implementation replay that would decide whether the seat may write could not run for this reason and is left for later.

### Removed

- Remove Gemini 3.8 Flash from routing. Its id stays valid as history input (`--prior-models`, `--unavailable-models`), so a loop holding an earlier attempt keeps working; it is never seated and its successors are not tracked.

## [1.23.1] — 2026-10-15 (a failed model is not a missing one)

### Fixed

- Stop charging a retry twice for the model that failed. Since 1.23.0 put Claude Sonnet 5.5 at tier 2, a retry after the xai seat failed reaches Sonnet through the balanced role's fallback list, and the router recorded that as a scarcity fallback (−0.06) on top of the failure the retry already pays for (−0.05): retries that sat exactly at the 0.60 threshold ended `ESCALATE_ROUTING` at 0.54 although nothing was missing. A role whose model only failed is now compared against its first eligible successor that did not merely fail, for every role (worker, reviewers, judge). The thresholds, tiers, penalties and the retry ladder are unchanged.
- Count actual scarcity when retry-aware routing changes the comparison. If author/write eligibility and a low-quota worker swap had hidden an unavailable successor, the baseline can now restore its fallback penalty; that penalty can lower confidence, change the review band, or trigger reclassification. When retry and scarcity both contribute, the same-family effort compensation note distinguishes them; the architect downgrade note remains neutral about the cause.
- Removing the retry-only penalty can lower a review band; the existing execution guard may then change the worker tier as well as the review seats. Risk-band and override floors still apply.

## [1.23.0] — 2026-10-15 (implementation replay, promotion and guard fixes)

### Changed

- Raise Claude Sonnet 5.5 (the Claude balanced model) to tier 2. A model that writes moves only when a review replay and an implementation replay agree; an implementation replay now exists — eight accepted findings from this repository, each fixed from its pre-fix tree and graded by the tests its real fix added — and it puts Sonnet 5.5 level with GPT-6.1 Sol there, as the review replay did. Retries after it fails now climb to Claude Fable 5.1, it can take tier-2 review and judge seats, and the execution band no longer raises it to Claude Opus 5.5; with every seat available the summed output price of the seated models falls 11%. In the 1.23.0 replay, 718 unknown-root-cause routes fell below the confidence threshold: 454 retries at 0.60 and 264 first REVIEW attempts at 0.65, before the fallback penalty reduced them to 0.54 and 0.59. Claude Haiku 5.5 stays at tier 0: its raise misses the rule's gate by 0.6 points. The model profile lists what moves.
- Break a tie between two same-tier models of the host's family by role when naming a `/model` for the host: a Claude host below a tier-1 or tier-2 ask is pointed at Sonnet 5.5, not Opus 5.5.
- Add the raise verdict to the tier method: a row moves up one tier when the suite separates its tier from the one above without it and it sits within five points of the weakest row above. One measurement can decide several rows; each verdict leaves out only its own row, against the registry as it stood before.
- Never let an investigation's unknown-root-cause promotion seat a weaker worker than the one the risk table chose. Under scarcity the fast role can resolve to a stronger model than anything the balanced role holds; the promotion used to move the worker to the balanced role by position anyway. It now keeps the table's worker wherever it resolves strictly stronger, and still moves the role at an equal tier. Under the deepest shortage replayed this gives 34 Claude Code investigations GPT-6.1 Sol instead of GPT-5.6 Terra — the worker the same task gets without the flag — and where Sol is then not left to review, the route asks a human, as it already did without the flag. The model profile lists what moves.
- State the execution guard's rule as it is enforced: a stronger worker from the execution band is adopted only when the review's depth stays the same, a deeper review included. A replay of yielding only to a shallower review moved 195 first attempts, every one of them raising the worker and the review together, so the guard is unchanged.

## [1.22.0] — 2026-10-15 (tiers measured against live models)

### Changed

- Measure tiers against the models the router actually seats. A tier's anchor is now the weakest measured live model holding that tier, never a retired generation or a seat under test, and a seat that writes moves only when a review replay and an implementation replay agree; the evaluation reference describes the method.
- Lower the Muse Spark and Gemini Flash reviewer seats to tier 0. Measured against the live tier-1 models, after measuring the two OpenAI models the first replay had skipped, both fall below the bar the earlier replay used. They keep their places in the fallback lists, so they are reached only where the models ahead of them are unavailable or ineligible for the route; there, a review seat whose band asks for tier 1 or more goes to a model that meets it when one is available (mostly GPT-6.1 Sol), and a low Claude quota no longer swaps a reading lead onto them. The model profile lists what moves.
- Treat a class promotion's "at least" role as a capability floor: on a first attempt an investigation with an unknown root cause goes to a model of at least the balanced role's tier rather than a lowered seat filling that role, unless no such model is usable or the floor would leave the route with no independent reviewers, which the route then notes.
- Keep Claude Haiku 5.5 at tier 0 and Claude Sonnet 5.5 at tier 1. The review replay does not separate either from the tier-2 average, and a review replay alone does not move a seat that writes; the model profile lists what a raise would have moved.

## [1.21.0] — 2026-10-14 (Haiku 5.5, measured reviewer seats, Gemini maker and Codex direction)

### Added

- Add a contained Gemini 3.8 Flash maker seat, the `agy-maker-v1` profile. The Antigravity CLI's write tools have no path containment of their own (an outside absolute path, `../`, a symlink, a hard link and a file under the home directory were all written in testing), so before the run the supervisor checks an agent limited to reading, writing and replacing files, a project that denies commands, MCP and URL access, telemetry off, a single-linked disposable workspace and canonical paths, and requires the macOS receipt guard, which now carries a kernel write fence: the workspace, the attempt's own temporary directory and the CLI log only — never the CLI's configuration home, and never a `.git`, `.hg`, `.jj`, `.agents` or `.gemini` path at any depth. The seat is recorded as probed but has no write authority, so the router never seats it.
- Offer the Gemini reviewer seat on Codex hosts, probed from a sandboxed `codex exec` session; it follows the Claude balanced model in the balanced worker's fallback list there.
- Discover newer Gemini Flash generations in model-sync: the agy model list is fetched by `run` only (the session-start tick stays offline), the effort suffix is stripped, and a newer id is probed through the reviewer profile. Newer Muse Spark ids are discovered too and reported, never published: the Muse stream carries no token usage, so the boot-overhead check cannot run.

### Changed

- Move the fast Claude worker to Claude Haiku 5.5, with the previous id kept as a history row. Its prices are a tenth of the previous generation's for prompts up to 100,000 tokens, with a higher tier for longer prompts; its tier (0) is inherited.
- Measure the Muse Spark and Gemini Flash reviewer seats by replaying three real reviews: both confirm tier 1 against the previous Sonnet generation, at about a quarter and a fifth of Claude Sonnet 5.5's recall. On Claude Code hosts the balanced worker's fallback list now puts the Claude balanced model first again, so where the xAI seat is unavailable, REVIEW and INVESTIGATION leads and those reviewer seats return to Claude Sonnet 5.5; Muse and Gemini review only where the Claude model is unavailable as well. Some routes under an OpenAI shortage give up a cross-family reviewer for it. The model profile lists what moves.
- The Codex-hosted Gemini reviewer adds a cross-family reviewer to many Codex routes when the Claude family is exhausted; its high effort ceiling adds a human-confirmation cause to critical routes that already asked for one.

### Fixed

- Accept a schema-less run of the reviewer profile only for model-sync's own probe, which still requires an exact `pong` answer; every other reviewer run keeps requiring the review schema.

## [1.20.0] — 2026-10-14 (Gemini Flash reviewer seat)

### Added

- Add Google's Gemini 3.8 Flash, run through the Antigravity CLI (`agy`), as a read-only reviewer seat on Claude Code hosts. It is bound to no role and is the balanced worker's second fallback there, after Muse Spark, so it reviews and reads only where neither the xAI seat nor the Muse seat is available for a route; it never fills a seat that writes, and Codex and Grok hosts never seat it. Its tier (1) is provisional: read from third-party benchmarks, not measured here. Its effort tops out at high.
- Add the `agy-reviewer-v1` seat profile. No `agy` flag contains a seat, so before the run the supervisor checks a dedicated agent whose tool list allows reading only, a project whose deny rules refuse writes, commands, MCP and URL access, telemetry off, the model, and the argv; after the run it requires the CLI's log to show the deny rules loaded and none refused. A `.to_gemini` dispatch without the profile is refused before it starts.
- Grade `agy -p --output-format json` output with `--output-envelope agy-print-json-v1`: only a `SUCCESS` status passes, an `error` key fails the attempt and its text is kept in the receipt. `verify-evidence` and observation receipt checks accept the format.

### Changed

- With both the xAI and the Muse seats unavailable for a route on a Claude Code host, the routes that would have seated Muse Spark seat Gemini 3.8 Flash instead. Where a floor asks a seat for very high effort, the route now asks for human confirmation more often, almost always on critical routes that already did. The model profile lists what moves.

### Security

- Refuse the Gemini seat when its working directory or any directory above it holds `.agents` or `.gemini` (the user's home partly excepted): the Antigravity CLI runs a workspace's hooks as host commands and lets its agents replace the reviewer's, which no permission rule stops.

## [1.19.0] — 2026-10-13 (Muse Spark reviewer seat)

### Added

- Add Meta's Muse Spark 1.3 as a read-only reviewer seat on Claude Code hosts, a fourth model family. It is bound to no role and is the balanced worker's first fallback there, so it reviews and reads wherever the xAI seat is unavailable for a route; it never fills a seat that writes, and Codex and Grok hosts never seat it. Its tier (1) is provisional: read from third-party benchmarks, not measured here.
- Grade `muse exec --json` output with `--output-envelope muse-exec-jsonl-v1`. The verdict comes from the final terminal event only, a failure reported anywhere in the stream fails the attempt, the receipt keeps the requested model and the provider's failure reason, and the stream may reach 16 MiB. A `.to_meta` dispatch without this envelope is refused before it starts, and `verify-evidence` and observation receipt checks accept the format.

### Changed

- With the xAI seat unavailable for a route on a Claude Code host, REVIEW and INVESTIGATION leads and some MEDIUM reviewers move from Claude Sonnet 5.5 to Muse Spark 1.3. Under an OpenAI or Claude shortage the router now finds a cross-family reviewer, sometimes in place of a stronger same-family one, and may give write work to the fast worker to keep that review. Write routes on the balanced worker note that the meta seat could not write there. The model profile lists what moves.
- Pin `--contributor-mode off` on the Muse seat: a Muse Code subscription defaults to letting the provider train on content, and the stream cannot show which mode ran.

### Fixed

- Grade a JSON envelope holding an integer literal longer than CPython's 4,300-digit limit as unparseable (`INVALID_OUTPUT`) instead of crashing the supervisor.

## [1.18.0] — 2026-10-06 (Claude Code status view)

### Added

- Show dispatched seats in Claude Code 2.1.287 and later: a `dispatch_agent.py run` in a Bash call is tracked from its command line and polled with `status` until it ends, on a status line such as `seats: codex·<model-id> RUNNING 4m/20m`.
- Toast each seat that finishes, and flag the states that need a person: `TERMINATION_UNCONFIRMED`, an orphaned or stale supervisor, a `RUNNING` receipt well past its deadline, a success `status` refused, a dispatch that wrote no receipt, and a claim left without one.
- Add `/router-seats`, a pane per attempt whose Status, Cancel and Verify buttons only fill the prompt (Verify leaves the route's expectations to you), with `/router-seats add <receipt-dir> <attempt-id>` for dispatches the mod cannot read and `/router-seats clear`.
- Warn in Claude Code, once per decision, when a route's review seat holds this session's own model, give a `REVIEW` route without `review_context` a one-time hint, and flag `claude --bare` seats and long macOS dispatches outside `caffeinate -i`.
- Toast model-sync retirement notices, deferred probes due again and probe runs in flight once at session start, with details in `/router-sync`.
- Note on every runtime when the declared host model holds a review seat and neither `implementer` nor `review_context` is declared; the seats stay as routed.

### Changed

- Document that a `claude -p --bare` seat fails `Not logged in`, and that idle sleep freezes a dispatch and its supervisor (wrap long macOS dispatches in `caffeinate -i`).

## [1.17.2] — 2026-09-30

### Changed

- Record the attended maker-seat probes for GPT-6.1 Sol and Claude Sonnet 5.5. Both passed, so the verification ledger no longer lists either maker seat as unverified.
- Measure whether Claude Sonnet 5.5 is tier-2 strength before moving its tier. On a replay of a real review from this repository, it found 21% of the known defects. The tier-2 seats found 31–42% and its predecessor 8%, so it falls short of the bar fixed before the run and stays at tier 1, now on measured evidence. The model profile and verification ledger give the method and its limits.

## [1.17.1] — 2026-09-30

### Changed

- Seat GPT-6.1 Sol as the reasoning specialist model after contained and effort probes by the local overlay. Its list price is unchanged at $2 / $10 per million input / output tokens, with cached input halved to $0.10. Its `capability_tier` is inherited from the Sol lineage, and neither its quality nor its maker seat was re-probed; the model profile and verification ledger say so. GPT-6 Sol stays valid as history input.
- Seat Claude Sonnet 5.5 as the Claude balanced model after the same probes, at unchanged prices ($2 / $10, $0.20 cached input). Its `capability_tier` is inherited from the Sonnet lineage, and neither its quality nor its maker seat was re-probed; the model profile and verification ledger say so. Claude Sonnet 5 stays valid as history input.
- Keep every tier and binding in place despite the new generations' launch benchmarks. The model profile records the vendor figures and a replay of each candidate change: Sonnet to tier 2, Sonnet as the default balanced worker, and Sol to tier 3.
- README: deep-loop 1.25.0 and later pass `policy_pin`, so an overlay publication no longer stops an in-flight deep-loop run; `DEEP_MODEL_ROUTER_AUTOUPGRADE=0` is now advised only for long runs on older deep-loop versions. A plugin update still needs a new run.

### Fixed

- Map MINIMAL effort to `low` for GPT-6.1 Sol, which rejects the `none` token the OpenAI family map sends.
- Disclose possible provider-side model substitution for `security_sensitive` work on the Claude senior and balanced seats, whose current generations keep refusal classifiers with a fallback path. The senior seat had lacked this disclosure since 1.16.0.

## [1.17.0] — 2026-09-28 (review sized to the band)

### Added

- Declare the model that already did a write task with RouteRequestV1 `implementer`: the route plans the review of that work against it, reports `worker_seat_state: already_executed`, lists only the review seats in `dispatch_seats`, and gates an implementer weaker than the worker the policy would have seated (`implementer_below_worker_tier`, exit 3, never deferred by a hotfix).
- Report `availability_snapshot.checks_available: false` (CLI `--checks-unavailable`) when a repository cannot run the deterministic checks a `LOW` review consists of; that review then seats a `MEDIUM` model reviewer.
- Pass your quota reading as `availability_snapshot.family_quota` (CLI `--family-quota openai=low`): `exhausted` withholds the family from every seat, `low` moves only the worker to a same-tier model of another family.
- Record the effort an attempt ran at and fresh evidence for a same-model retry on typed attempt records (`effort`, `retry_evidence_sha256`).
- Emit `review.mode` (`model_review` or `deterministic_checks`), `worker_seat_state`, `implementer_declared` and `implementer_source` on every route.
- Adopt `--ignore-user-config --ephemeral` for the read-only Codex reviewer seat from Claude Code after a paired measurement cut its boot input by 27%; such a session cannot be resumed and ignores your `config.toml`.

### Changed

- Review a `LOW`-band route by the deterministic checks it names (`tests`, `lint`) instead of the worker's own model; the caller owes the checks before accepting the work, and a dispute, unavailable checks or a `local_policy` reviewer or family floor take the route to the lowest band that carries them.
- Cap a `LOW`-risk task's table effort at `MEDIUM` unless it has an unknown root cause or any prior attempt on record; execution floors, local minimums and compensations still win.
- Count uncertainty once: when its double weight alone lifted the band, the same uncertainty no longer promotes the review again, while the reported confidence and `ESCALATE_ROUTING` keep the full penalty and the worker never loses a tier.
- Seat the lowest-tier `MEDIUM` reviewer that reaches the band floor and the implementer's tier, cross-family first, and gate a `MEDIUM` review below the implementer's tier.
- Retry a capability failure on the same model one effort above every effort any of its records ran at when that failure declares its effort and fresh evidence, it is the only model that failed, it is within `retry.same_model_higher_effort`, the next effort is within its ceiling, and the settled route still seats it.
- Count a `REVIEW` task's lead as reviewer-1 of its band, with or without `review_context`, so a `HIGH` or `CRITICAL` review no longer adds two more reviewers of the review.
- `minimum_reviewers: 2` on a `LOW` route now routes at `HIGH` instead of stopping at `UNSATISFIABLE_LOCAL_POLICY`.
- Weaker than 1.16: 5,136 of the 104,640 routes in the release measurement grid lose `LOW`'s model reviewer, by rule (C3), and 24 `LOW` `REVIEW` leads run at the worker's effort.
- Weaker than 1.16: 7,506 routes review one band lower where uncertainty had promoted its own band (C1-iii) — 6,860 of them at `HIGH` instead of `CRITICAL`, without its human gate — and 33 `minimum_reviewers: 2` routes that relied on that promotion stop at `UNSATISFIABLE_LOCAL_POLICY`.
- Weaker than 1.16: 7,069 `MEDIUM` reviews seat a lower-tier reviewer at the floor (C4), and 8 are gated below an implementer no free model matches.
- Weaker than 1.16: 7,408 retries keep the failed model one effort higher instead of climbing a tier (C5); 2,573 of them are reviewed by lower-tier seats, 164 one band lower (120 no longer `CRITICAL`), and 1,968 seat a judge where 1.16's stronger worker left no model to adjudicate (`no_adjudicator`).
- Weaker than 1.16: a `REVIEW` route without context reviews with one seat fewer (REVIEW lead), so 1,977 routes lose `cross_family_review` (a lone lead has no second family) and 623 count a lower-tier lead as a reviewer.
- Weaker than 1.16: with an `implementer` declared, 549 reviews share one family where only it supplies the band's tier; with a quota reading, an `exhausted` family thins the slate like withheld models (601 routes lose `cross_family_review`, 607 seat lower-tier reviewers, 31 a lower-tier worker).
- A `LOW`-risk task's worker effort drops from the table's `HIGH` to `MEDIUM` on 3,132 routes (C2); weaker than 1.16 on 24 of them, where that worker is a `LOW` `REVIEW` lead with `review_context`, so its review seat runs at `MEDIUM` instead of `HIGH`.
- deep-loop does not enforce the `LOW` deterministic checks, as it did not dispatch the `LOW` reviewer before.
- Updating stops an in-flight deep-loop run on the policy digest change; finish running loops first. A request using a 1.17 field gets exit 2 from 1.16.

### Removed

- Remove `review.MEDIUM.preferred_by_implementer`, replaced by the floor fit.

## [1.16.1] — 2026-09-26

### Changed

- Seat GPT-6 Sol as the reasoning specialist model after contained, effort and maker-seat probes by the local overlay; its list price is lower, $2 / $10 per million input / output tokens against $4 / $20. Its `capability_tier` is inherited from the Sol lineage and its quality was not re-measured, which the model profile and verification ledger state; GPT-5.6 Sol stays valid as history input.
- Seat GPT-6 Luna as the fast worker model after the same probes; its list price is lower, $0.10 / $0.50 per million input / output tokens against $0.20 / $1.20. Its `capability_tier` is inherited from the Luna lineage and its quality was not re-measured, which the model profile and verification ledger state; GPT-5.6 Luna stays valid as history input.

### Fixed

- Release a quota deferral as soon as a fresh usage reading has room, instead of holding the family until the recorded reset time.
- Drop a deferral once its successor is already the live model, so a recovered quota no longer wakes the SessionStart tick on every session for nothing.

## [1.16.0] — 2026-09-25

### Added

- Declare a vendor lineage on every dispatchable registry row, and refuse a policy whose row id breaks its lineage template or whose id another row already holds.
- Follow each lineage on your machine: a local model overlay finds a successor id in the CLI model catalogs offline (without a Claude catalog cache, through one contained alias probe per Claude row), verifies it with contained read-only probes, and publishes it, so the router seats that row on the new id with the tier inherited, the price unavailable and a note that the maker seat was not re-probed.
- Report overlay provenance on every route as `model_overlay`, and fail closed with `MODEL_STATE_UNAVAILABLE` when the committed local state is damaged or the state root fails admission; that route names no model and carries every documented route key as null or empty.
- Add the `model_sync.py` commands `status`, `revert`, `unblock`, `disable`, `enable`, `repair`, `quota`, `probe-maker` and `promote`, with `DEEP_MODEL_ROUTER_AUTOUPGRADE=0` and `DEEP_MODEL_ROUTER_OVERLAY=off` as off switches.
- Accept `policy_pin` (`--policy-pin`) to reproduce the routing policy of a retained overlay generation, or the bundled policy that preceded the first one; a pin no retained generation matches, or one a later revocation invalidated, is refused.
- Ship a SessionStart hook that runs an offline tick and starts a detached probe run only when a successor is due.
- Read codex text and JSON output as answer envelopes that record the model the CLI reported and the token usage, failing closed on a failed or unfinished turn.

### Changed

- Seat Claude Opus 5.5 as the senior engineer model after contained, effort and maker-seat probes; its list price is lower, $4 / $20 per million input / output tokens against $5 / $25. Its `capability_tier` is inherited from the Opus lineage and its quality was not re-measured, which the model profile and verification ledger state; Claude Opus 5 stays valid as history input.
- Key superseded model rows as history rows named `<seat>@<id>` instead of `_retired` keys; their ids stay valid history input and are never seated.
- Refuse every `--receipt-guard` dispatch with a codex child, which always runs its own sandbox, unless the caller opts in with `--allow-nested-sandbox no-file-access`.
- The GPT-6 Sol and GPT-6 Luna successors of the OpenAI reasoning and fast worker seats are not in this release: the Codex usage quota deferred their probes, and they follow in a patch release.
- Updating stops an in-flight deep-loop run on the policy digest change: finish running loops before you update, restart a stopped loop as a new run, and set `DEEP_MODEL_ROUTER_AUTOUPGRADE=0` during long runs, because an overlay publication has the same effect.

### Security

- Open local model state relative to one verified directory handle, accepting only single-linked regular files owned by the current user with owner-only permissions under a size cap, and parse them as strict JSON.
- Document the SessionStart hook's trust boundary: Codex's hook approval covers the command string, and the script it runs is trusted as installed plugin code.

## [1.15.0] — 2026-09-22

### Added

- Grok 4.6 stays valid as history input — `--prior-models`, `--unavailable-models`, `--host-model` — as a non-dispatchable registry row, so a control loop holding a pre-upgrade failure keeps working; it is never seated.

### Changed

- Bind the balanced worker seat to Grok 4.7, xAI's new default model. Model acceptance, the effort ceiling and the reviewer and maker seat recipes were probed on it; the published prices, the 200K whole-request tier and the 500K context window were re-read and are unchanged. Routing, bindings and `capability_tier` stay where they were.
- Record the balanced seat's quality evidence as inherited rather than current: the head-to-head scores on file were measured on Grok 4.6 and were not re-run, so tier-1 fitness for this seat is now an assumption carried over, and the model profile and verification ledger say so.
- Record dated provenance for the xAI rates. The seat still reports an unavailable reference quote, because xAI publishes no cache-write rate and inventing one would state a number as evidence.

### Fixed

- Grade the Grok sandbox attestation at every location the CLI writes it. Grok 1.0.40 moved that log, so a write-seat dispatch failed closed as unattested even when the sandbox was enforced, leaving the seat undispatchable; the supervisor now reserves and reads each known location, and the shipped maker recipe denies every location it reads.
- Refuse a sandbox attestation the supervisor did not reserve. Replacing the reserved log with a file of the child's own previously graded as genuine, because only its link count was checked; the reservation is now held open and pinned by inode. A location that has gone missing, one that is not the reserved inode, and two locations that disagree are each refused with their own reason.
- Refuse a symlink inside a maker seat's working directory before launch, as hard links already were. A path-scoped write rule cannot tell a second name from the file it names, which is the whole reason that audit exists.

## [1.14.0] — 2026-09-07

- Add opt-in, source-backed model diagnostics and dated API price quotes; refresh Sol promotional rates and cache-write axes. Publish 24 native diagnostic calls without claiming global optimality or changing routing defaults.

- Add an explicit Darwin receipt guard with kernel-canonical paths, ancestor and hard-link protection, a live denial probe, and recipe-bound evidence verification.

- Serialize terminal receipt publication, persist cancellation intent before signals, and return exit8 with retained claims when evidence publication fails; classify publication failure as operational.

- Jointly assign eligible fallback models when a slate lacks depth, distinctness, or a judge; explicit source reviews count the lead once and provide canonical `dispatch_seats`.

### Added

- Receipt-backed observation checks now verify outcome, role, model and effort claims and permit uniquely evidenced served-model identity.

- Typed attempt history separates capability escalation from operational recovery while counting all attempts toward the retry limit.

- Fingerprint-bound source-author exclusions for existing-artifact review tasks, independent of the host model declaration.

- GPT-6 Astra for frontier reasoning, upper OpenAI-only roles, and architect fallback, with Sol retained for senior work and fallback.
- Model-specific native effort mappings so models without disabled reasoning receive `low` for a `MINIMAL` request.

### Fixed

- Reject ambiguous or malformed routing JSON without coercing boolean or availability values, preserving valid null and CSV inputs.
- Validate observation JSON values, booleans, enums and calendar timestamps strictly, and reject FIFO inputs/references without blocking.

- Prevent on-disk success from overriding a supervised failure, and reject incomplete or unpublished success in status, cancellation, and review-evidence checks.
- Refuse pre-existing output paths without truncation and bound plain-output and receipt reads to avoid FIFO hangs.
- Read the explicit final review section, rejecting conflicting and quoted verdicts; require a boolean Claude error discriminator.

## [1.13.0] — 2026-09-03 (two-axis routing)

### Added

- An execution-difficulty axis: `execution_score` (3×complexity + 2×uncertainty +
  `unfamiliar_codebase` + `tool_heavy` + `cross_service_change`) and `execution_band`
  (EASY / NORMAL / HARD / VERY_HARD) are computed alongside the risk score and
  emitted on every route, terminal ones included.
- `execution_selection`, a class × execution-band worker table. The worker is the
  stronger of that cell and what the class × risk-band table would have selected,
  compared on the resolved model's capability tier; the risk-band selection remains
  a floor, and the execution cell yields whenever adopting it would change the
  review or control contract for the worse.
- Effort floors `execution_HARD: HIGH` and `execution_VERY_HARD: VERY_HIGH`.
- `router.bands`, `router.score_weights`, `execution.bands` and `execution.score_weights`
  are validated for shape and contiguity at load.

### Changed

- A technically hard but isolated task now escalates its worker without touching
  its review depth: review depth still follows the risk band alone. No route
  receives a weaker worker than in 1.12.1, and on any route 1.12.1 could already
  route, none gains a terminal state or a human control it did not have. A route
  1.12.1 could *not* route can become routable — when the stronger worker meets a
  `local_policy` capability floor, or when it frees an independent reviewer pair
  that `INDEPENDENCE_UNAVAILABLE` had blocked. Such a route is newly executable
  rather than newly restricted, and it may carry controls the terminal one never
  reported (a terminal route states no review contract at all).
- On a MEDIUM route whose worker rose from the fast tier, the single reviewer is
  now chosen for that stronger worker by the existing cross-family rule.
- `unfamiliar_codebase` and `tool_heavy` are consumed by the execution axis; they
  were accepted and ignored before. `cross_service_change`, which already chose the
  `multi_system_refactoring` effort for REFACTORING, now feeds execution difficulty
  for every class.
- The annotated route inventory moved from `SKILL.md` to `references/control-loop.md`,
  which is now its only owner. The Codex plugin description names both axes.

## [1.12.1] — 2026-09-03 (an unambiguous citation)

### Fixed

- The D-14 ledger row names the directory its acceptance receipt lives in. Two
  receipts share that attempt id with opposite outcomes, and the failing one
  sits at the shallower path, so a reader chasing the bare id met it first.

## [1.12.0] — 2026-09-02 (grok-hosted Claude reviewer seat)

### Added

- `transports.grok.to_claude.mechanism_reviewer`: a separately verified,
  read-only Claude reviewer recipe using `--permission-mode plan`,
  `--allowedTools Read,Glob,Grep,LS`, and `--strict-mcp-config`. The general
  mechanism remains unchanged and write-capable.

### Changed

- The dispatch contract records how a headless grok host can launch the
  supervisor without mistaking a bare-echo allow path for proof, and why a
  sandboxed outer host can hide the Claude child's keychain.
- Claude bridge boot savings are documented as environment-dependent: the
  strict flag removed about 80% when global MCP connectors actually
  handshook, while an earlier grok-host probe saved about 10% because those
  schemas were absent. That earlier ~10% result was not reproduced — the
  re-probe from a grok host measured the 80% figure instead — and its
  original cause remains unresolved.

### Fixed

- Claude transport ledger matching and documentation fences are now
  direction- and seat-specific, so a general mechanism row cannot silently
  vouch for a reviewer mechanism whose argv differs.

## [1.11.1] — 2026-09-02 (why the artifact pin stays)

### Changed

- The dispatch contract records that the artifact identity pin also refuses a
  second laundering sequence needing no hard link — write outside the root,
  rename in — and that no pre-spawn audit of the child's tree can stand in for
  it. The verification ledger carries why a content-certification mode was
  designed, implemented, reviewed and withdrawn, so the standing guidance is
  unchanged: certify a Claude seat's output by a caller-side content hash
  beside the receipt, and do not declare `--require-artifact` for such a seat.

## [1.11.0] — 2026-09-02 (Claude envelope, stricter verdicts)

### Added

- `--output-envelope claude-print-json-v1` grades a `claude -p --output-format
  json` document through the same gate as the grok format, reading that
  format's own key names and requiring its `type`, `subtype` and `is_error`
  discriminators to agree that the turn finished.
- A receipt's envelope carries `usage`, the child's own token accounting, so a
  caller measuring context or boot cost reads the receipt instead of scraping
  the retained stdout. Both formats carry counts; only finite non-negative
  numbers are kept.
- A receipt records the `verdict` it parsed and whether it was
  `verdict_recovered`; `verify-evidence` notes a recovered one.

### Fixed

- `verdict: PASS | PASS_WITH_CHANGES | FAIL` — the format a review prompt
  quotes — is no longer accepted as a verdict, including at line start where it
  always was. A seat that echoed the instructions and reviewed nothing no
  longer grades as having reviewed.
- A verdict that a headless format ran into the narration in front of it is no
  longer graded as no verdict at all, on the envelope and plain-stdout paths
  alike. The last unanchored verdict counts when the schema's second field is
  on the next line and in range.
- A `.to_xai` dispatch may no longer declare another vendor's envelope format,
  and `verify-evidence` refuses a receipt that did.

## [1.10.1] — 2026-09-02 (registry-id provenance)

### Changed

- The verification ledger records that `claude-haiku-4-5-20251001` and
  `claude-haiku-4-5` resolve to different served models, so the registry keeps
  the dated pin rather than dropping the suffix.

## [1.10.0] — 2026-09-02 (honest promotion record, bound write seats)

### Fixed

- A route promoted for low routing confidence no longer contradicts itself.
  Promoting the review band reseats reviewers, which can retire the fallback
  whose penalty triggered the promotion; the route now carries a note saying the
  promotion was decided on the pre-promotion plan and that the reported
  confidence is the promoted plan's, naming both numbers. The band still stands.

### Added

- A direction that declares `write_verified: true` without a maker seat now
  needs a verified ledger row naming it, and the router refuses to load a config
  where one is missing. Four directions were authorising write dispatch on
  nothing but a non-empty recipe string.
- The dispatch contract records that a Claude seat's output cannot be certified
  with `--require-artifact` — its file tools install content on a new inode,
  while an OpenAI seat truncates in place — and says to certify such a seat by a
  content hash recorded beside the receipt instead.

## [1.9.0] — 2026-09-02 (Fable 5.1, lean Claude bridge seats)

### Changed

- The grok host's Claude bridge seats — reviewers and workers alike — no
  longer load the user's global MCP servers (`--strict-mcp-config`); a caller
  that needs one adds `--mcp-config <file>` immediately after `-p`. The same
  recipe was probed from a nested `codex exec` turn under grok, not from an
  interactive Codex session.
- `principal_architect` is Claude Fable 5.1. Claude Fable 5 stays valid as
  history input (`--prior-models`, `--unavailable-models`, `--host-model`)
  and is never seated.
- A single fallback no longer raises the review band by itself. When both
  the old and new penalty still record a fallback, `routing_confidence` is
  higher by 0.04.

### Added

- A route whose declared host model is not in the registry carries a note
  saying the registry may be stale.

## [1.8.0] — 2026-09-01 (grok maker seat)

### Changed

- Claude Code write routes seat `xai_frontier` again. The skip note is
  replaced by a disclosure that dispatch must use
  `--seat-profile grok-maker-v1`. Codex-hosted write routes still skip xai.

### Added

- **Claude Code → xAI write-capable maker seat**, under supervisor
  prevention. `transports.claude_code.to_xai.mechanism_maker` plus
  `write_verified: true` plus a `verified` ledger entry. The argv is not
  containment: path-based sandbox still cannot tell a hard link from the
  file it names. Dispatch MUST use `--seat-profile grok-maker-v1`.
- `dispatch_agent.py`: `--child-cwd` / `--require-single-linked-cwd` (refuse
  spawn if any regular file in the child tree has `st_nlink > 1`);
  `--grok-home` / `--grok-auth-seed` (attempt-private home, auth copied onto
  a new inode); `--expect-sandbox-enforced` (grade
  `$GROK_HOME/sandbox-events.jsonl` `ProfileApplied.enforced`);
  `--seat-profile grok-maker-v1` (all of the above, plus envelope and
  session evidence, or pre-spawn refusal).
- The same maker argv is mirrored on `codex.to_xai` but that direction
  stays `verified: false` / `write_verified: false`.

### Security

- Hard-link escape remains possible at the grok argv: a planted alias
  inside cwd still overwrites the outside inode, including under a custom
  profile that denies the outside path (grok 1.0.13 / Darwin arm64). The
  shipping claim is supervisor prevention plus a tools whitelist that
  cannot `ln`, a per-attempt `GROK_HOME` (workspace write grants follow
  `$GROK_HOME`, not `~/.grok`), a fail-closed custom profile, and a deny
  rule on the events log so the model cannot forge `ProfileApplied`.

## [1.7.0] — 2026-09-01 (write-seat routing)

### Changed

- **A route whose worker has to write is no longer staffed by a model this
  host has no write-capable recipe for.** The router now reads the
  `transports` table: a direction that ships only a read-only seat cannot fill
  a write seat. On the Claude Code and Codex hosts this moves the xai worker
  off write-capable work, which callers were previously doing by hand with
  `--unavailable-models` — stop doing that for this purpose, it withholds the
  model from the review seats too. Nothing changes for a host's own family
  (the native seat needs no recipe), for read-only seats, or on routes
  declared `read_only`.
- Restoring a direction takes three things together: the maker recipe, the
  direction's `write_verified: true`, and a verification-ledger entry recording
  the probe. The coupling is a lookup, not a rule about a provider — but a
  recipe added without the probe authorizes nothing.

### Added

- `task_write_seat`: the class default for whether a route's worker writes.
  Fail-closed — only the two classes whose worker output is a judgement
  (`REVIEW`, `INVESTIGATION`) default to `read_only`.
- `--worker-seat write|read_only` and RouteRequestV1 `worker_seat` override
  that default per route, in both directions. An undeclared seat hashes
  exactly as it did before the field existed.
- `worker_seat` block on every route: the kind applied, where it came from,
  and the families this host can dispatch write work to. When the requirement
  moved the seat, an id-free note records it — in `notes`, as the binding
  decision it is, never in `fallbacks_applied`, so it does not spend routing
  confidence or promote a review band.
- `write_verified` on each transport direction: the sole authorization for
  cross-family write dispatch. `verified` attests the direction — for `to_xai`
  it attests the reviewer seat while the ledger records the maker seat as not
  shipped — so it never authorized write work on its own. Policy refuses a
  `write_verified: true` that no write-capable recipe backs or that the
  verification ledger contradicts, and refuses a `degraded_binding` that makes
  a bridged family look native.

### Security

- The grok maker seat stays unshipped, now on measured 1.0.13 evidence rather
  than 1.0.5's. Re-probed 2026-09-01 on grok 1.0.13 / darwin with the same
  shipping-candidate argv: a hard link inside the working directory still
  overwrites the external inode it aliases, and still does so under
  `--sandbox strict` — a path-based sandbox cannot tell a hard link from the
  file it names, and the kernel records no violation because the path used is
  genuinely inside the workspace. Two further containment facts are now on
  record: `~/.grok` is writable under both profiles (config, sandbox and
  trusted-folder state included; only the hooks paths are protected, and by a
  cancelled turn rather than a kernel denial), and the session summary reports
  a requested sandbox profile with no evidence it was enforced.

## [1.6.0] — 2026-09-01

### Added

- Optional `host_seat` declaration (`--host-model` / `--host-effort`,
  RouteRequestV1 `host_seat`) — the router reports how the host session
  compares to the orchestrator profile the policy asks for.
- `host_seat_advisory` block on every route: the orchestrator ask
  (tier/effort/raised_by) and declared-host comparisons; an
  `upgrade_recommended` advisory and an id-free note when the host is
  below the ask. The route itself never changes.

### Changed

- `router.default_orchestrator` / `default_orchestrator_effort` are now
  read and validated by the router (previously caller guidance only).

## [1.5.1] — 2026-08-29 (grok-hosted bridge verification)

### Changed

- `grok.to_claude` and `grok.to_openai` are now verified from a Darwin grok
  host: trivial round-trip, the reviewer-seat models addressed, and two
  concurrent read-only reviewer seats completing with schema-valid verdicts
  under the dispatch supervisor, with distinct receipt attempt ids as the
  isolation evidence. The verification ledger records the host platform,
  CLI versions, and date. A grok-hosted dual review over these bridges is
  no longer built on an assumption.
- Grok native subagent isolation remains unverified and is deliberately
  untouched by this probe: a grok-native dual review is still degraded
  unless both reviewers run as separate processes.

## [1.5.0] — 2026-08-25 (grok seat integrity)

### Added

- Dispatches can declare a grok stdout envelope (`--output-envelope grok-headless-json-v1`): the turn's `stopReason` is graded, and only `end_turn` can be a success — a cancelled turn exits 0 and could previously be recorded as SUCCEEDED.
- Dispatches can require the files a seat was supposed to produce (`--require-artifact`, `--artifact-root`, `--require-artifact-sha256`, `--require-artifact-allow-unchanged`), proving existence, containment and a digest before SUCCEEDED — and proving the file is this attempt's work, not a leftover, against a baseline captured before launch. A required artifact must be the only name for its inode, and a baseline that cannot be read is treated as absence only on a confirmed `ENOENT` — every other read error is refused before the attempt starts.
- Dispatches can read the grok session directory (`--session-evidence`, `--session-id`) so a receipt records the effective agent, sandbox profile and served model alongside the requested ones, bound to the attempt by session id and launch time. Failed, timed-out and unconfirmed-termination receipts carry the same evidence, recorded but never graded, so the audit trail survives the outcomes that most need it.
- `--expect-effective-agent` and `--expect-sandbox-profile` refuse success when the effective agent or sandbox differs from what the seat asked for, so a write-capable seat cannot silently inherit a read-only default.
- Receipts carry `result.invalid_reasons`, naming why an attempt was rejected — a cancelled turn and an unusable evidence set are now distinguishable from a model that failed the work.
- `transports.*.to_xai` now carries a verified read-only grok reviewer seat recipe whose tool surface excludes the terminal, MCP meta-tool and web search.

### Changed

- `verify-evidence` rejects a `to_xai` receipt that carries no envelope or session evidence, and any receipt whose envelope did not end `end_turn`. Receipts written by 1.4.x are affected: verify an older evidence set with the version that produced it.
- A dispatch whose `--transport-id` ends `.to_xai` must declare the envelope and session evidence; a partial declaration is refused before the attempt starts.
- Grading now re-checks the deadline immediately before recording success, and the artifact hash is abandoned rather than allowed to run past it.

### Security

- Evidence files are opened without following symlinks and without blocking on a FIFO, and the artifact containment root is pinned before launch, so a supervised child cannot redirect the supervisor's reads or its own proof of work outside that root.
- A required artifact with more than one hard link is refused — before launch as a usage error, and during grading as `artifact_multiply_linked` with no digest recorded. Containment fences a path, but a write lands on an inode: a second name inside the root for a file outside it would otherwise be overwritten through a path the receipt called contained.
- A required artifact must still be the inode it was pinned to before launch. Sampling the link count at launch and at grading left the whole attempt in between unwatched: a child could hard-link an outside file at the required path, write through it, remove that name and leave a fresh single-linked file behind, and both samples would read `1` under a `contained: true` / `changed: true` SUCCEEDED. Every required path is now bound to one `(st_dev, st_ino)` before launch — an absent one by a reservation the supervisor creates and withdraws if the child never writes it — held open for the attempt and re-checked at grading as `artifact_identity_replaced`. This means a required artifact must be written **in place**: `rename`/`os.replace` over one installs a new inode and is refused. A required artifact that was never produced is still `artifact_missing`, and the supervisor still cannot stop an unconfined child from writing outside its root — only from being certified for it.
- Reading a session evidence directory can no longer cost an attempt its outcome. A post-open read error on `events.jsonl` or a `json` parse that raised something other than a decode error escaped the best-effort terminal collection and reached the crash handler, which relabeled an already-decided FAILED or TIMED_OUT receipt as CANCELLED / TERMINATION_UNCONFIRMED and exited 9. Both reads are now individually guarded and produce the same always-present null shape, with a new `session_evidence.unreadable` flag distinguishing "could not be read" from "was never written".
- The supervisor's own file I/O can no longer manufacture or erase artifact evidence. A short but successful `write` of the pre-spawn reservation was recorded as if the whole body had landed, so a child that produced nothing could be graded against a truncated marker and certified for it; the reservation is now written in a complete loop, and anything short of the whole body fails before launch (exit 2, no receipt, no claim, no leftover file). An error while withdrawing a reservation aborted the release loop, leaking the current and later descriptors and returning exit 9 over an already-persisted FAILED or TIMED_OUT receipt; release is now per entry, closes every pin in its own `finally`, and can no longer change a persisted outcome. And a failed `unlink` was ignored while the record was rewritten to `exists: false`, so a receipt denied a file that was still on disk; the record now follows the unlink, and the leftover is named by a new `artifact_reservation_cleanup_failed:<path>` reason alongside the unchanged `artifact_missing:<path>`.

### Removed

- The single `transports.*.to_xai.mechanism` string is replaced by per-seat recipes. No write-capable grok seat recipe ships in this release: measured on grok 1.0.5, a hard link inside the working directory defeats both the path-scoped write rules and `--sandbox workspace`, so a write through it reaches files outside the directory. Route write-capable work away from the xai worker until that is closed.

## [1.4.0] — 2026-08-20 (RouteObservationV1)

### Added

- A validator for RouteObservationV1 records: it checks the observation schema and can verify referenced files and dispatch receipts without copying raw producer output.

## [1.3.0] — 2026-08-20 (latency-sensitive binding)

### Added

- `latency_sensitive` now decides the same binding as `large_context`: a task carrying it routes `worker_balanced` to the Claude balanced seat. The 2026-08-20 B.1 repeat eval tied quality 15/18 and recorded lower sonnet median latency in every task type; default bindings and capability_tier are unchanged.

## [1.2.1] — 2026-08-20 (balanced-seat repeat eval)

### Changed

- The worker_balanced pair (grok-4.6 vs sonnet-5) was re-measured on 6 multi-file tasks × 3 repeats: quality remains tied at 15/18 each, and sonnet's median latency was lower in every task type, so a latency-sensitive routing rule is now a design candidate — not implemented; a 180K/230K follow-up cell (2 tasks × 1 × 2) also tied on quality. Bindings and capability_tier are unchanged.

## [1.2.0] — 2026-08-19 (evidence linkage)

### Added

- Every route now emits `request_sha256` and a deterministic `decision_fingerprint`; dispatch receipts can carry them (`--decision-fingerprint`, `--policy-sha256`, `--transport-id`, `--host-cli-version`) and `verify-evidence` checks them with `--expect-fingerprint` / `--expect-models`.
- Receipts declare requested-vs-served identity explicitly: `observed_model_id` / `observed_model_source` slots (honest defaults — no transport can observe the served model yet).
- `routing_confidence_kind` labels the confidence value as a heuristic gate score, not a calibrated probability.
- The registry records the OpenAI GPT-5.6 272K long-context tier with an explicit boundary vocabulary, standard cached-input rates for all seats, and ledger entries for the pricing boundary and Fable 5's provider-side substitution.
- Routes seating a model with a declared served-model caveat disclose the substitution possibility in their notes.

### Fixed

- `policy_sha256` now digests the policy actually in use, so a config injected through the library API no longer reports the on-disk digest, and a config mutated in place between routes is re-read rather than answered from a stale cache — one fingerprint identifies one decision.
- Model profiles no longer describe worker bindings' quality as unmeasured; the effort table no longer lists work types the policy removed; the xAI long-context boundary reads "at or above 200K".

## [1.1.1] — 2026-08-18 (binding quality probed)

### Changed

- The worker_fast and worker_balanced bindings' quality is now measured, not merely assumed: a discriminating 446-node hidden-test head-to-head found haiku marginally ahead of luna and a tie at ceiling for grok-4.6 vs sonnet-5. Both bindings and every `capability_tier` are unchanged — they continue to rest on the verified price advantage — and the verification ledger records the scores, failure modes, and latency.

## [1.1.0] — 2026-08-18 (design and pricing audit)

### Added

- `large_context` now decides a binding: a task carrying it routes `worker_balanced` to the Claude balanced seat, because the xAI seat re-bills the whole request at double rate past 200K input tokens and its window ends 500K earlier.
- The registry records the xAI long-context price tier and context window, and the model profile states the comparison as the conditional one it is.

### Fixed

- `local_policy` values are validated, not only their key names: an unknown effort level was reported as an applied floor while being silently ignored, and a non-numeric tier crashed with the status reserved for internal errors. Both are invalid input (exit 2) now.
- The CLI locator resolves in its documented order — env, root, Claude cache, Codex cache — instead of letting `.codex` win by alphabetical accident, picks the highest version by number rather than by string (`1.9.0` used to beat `1.10.0`), and refuses a source checkout on every tier rather than only the first.
- `dispatch_agent.py status` on an unknown attempt id answers with one sentence and exit 2, like `cancel`, instead of a traceback.
- Documentation drift against the policy file: the REVIEW/CRITICAL worker, the missing `concurrency_sensitive` override, and the missing `termination_unconfirmed` operational flag.
- README now states the PyYAML requirement and that the human-gate exit status is configurable over 3..255.

### Removed

- `review.MEDIUM.reviewer_count` and `review.MEDIUM.prefer_cross_family`: both were read and neither had any effect. The behaviour they described is unchanged and now documented as the constant it always was.
- Three `effort_by_work` entries nothing selected, and an unused `implementation_role` task field.

## [1.0.1] — 2026-08-17

### Fixed

- Corrected Claude Sonnet 5 list price to $2 / $10 after that introductory rate became the permanent published price.

## [1.0.0] — 2026-08-17

### Added

- First public release of the shared decision plane for Claude Code, Codex, and Grok.
- Skill-driven classification plus a deterministic scorer that emits a RouteDecisionV1 (band, worker, effort, review policy, honest independence).
- RouteRequestV1 file input, local-policy merge, and availability-aware fallbacks that never drop a HIGH or CRITICAL floor.
- Background dispatch supervisor with a wall-clock deadline, process-group kill ladder, and a completion receipt distinct from isolation evidence.
- Host-neutral CLI locator that refuses sibling source trees and personal skill symlinks.
- Public plugin surface matching the rest of deep-suite: bilingual README and CHANGELOG, CONTRIBUTING, SECURITY, and LICENSE.
