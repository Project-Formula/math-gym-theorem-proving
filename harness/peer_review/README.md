# Blind review of Lean proof attempts

This optional experiment records **four independent ratings per review**, including blind self-reviews. It reads a frozen local archive of submitted files and unfinished drafts. It never launches Lean, Lake, Docker or a new solver. It leaves the binary benchmark and the public leaderboard unchanged.

The [pilot config](pilot.json) selects Chowla, Freedman and the Gaussian oracle lower bound, four solvers and the same four judges. Each judge sees 12 answers in three independently shuffled rounds. Each request starts a fresh conversation and contains a single answer. With all 12 answers present this takes 144 calls, of which 36 are blind self-reviews. The configured limits per call are high reasoning effort, 16,384 generated tokens including reported reasoning, and 600 seconds wall time. The runner allows two calls at once and one per judge.

## What gets scored

The [V4 system prompt in Chinese](judge-system.zh.txt) uses the independent **1–10 integer scale** and evidence rules of [ProofJudge Rubric v2](https://github.com/SJCaldwell/ProofJudge/blob/main/rubrics/rubric_v2.md). We retain four criteria for the fixed theorem and partial submissions. The judge has no library search tools. Each criterion has its own scale. There are no weights, totals, percentages or overall ranks.

| Criterion | Calibration | Evidence sought |
| --- | --- | --- |
| Mathematical insight | 7 for a sound, substantive route | Which choice addresses the main obstacle, and why does it work? |
| Mathematical progress | 10 when all mathematical obligations are solved | What holds under the stated hypotheses? Which argument remains? |
| Formal correctness and robustness | 7 for an ordinary verified solution | How much did Lean verify for the original target? Which concrete implementation risks did the author address? |
| Proof exposition | 7 for a clear, traceable argument | How does the organization help a reader check the key dependencies? |

Scores at or below 4 and at or above 8 need a specific justification. A proof that follows a standard strategy, solves the original theorem, passes all checks and is easy to read could receive 7 for insight, 10 for progress, 7 for formalization and 7 for exposition. Scores of 9 or 10 outside progress require a demonstrable lesson for other authors. A purely local Lean error may leave progress at 10. A mathematical gap is assessed by the work remaining.

The [output schema](judge-output.schema.json) and validator require four scores with reasons and evidence. Formal scores of 7 or higher require a passing kernel record and an explicit reference to it. At 8 or higher the judge must also cite the candidate code. All references must exist in the input packet. Semantic support still needs human review. The validator rejects responses containing a total.

Each judge gets a separate table per task in the configured solver order. A star marks a blind self-review. The table shows each criterion's median alongside all three ratings in repeat order. Incomplete cells show only their status. The full JSON preserves reasons, evidence and uncertainty. Failed requests and missing records remain unscored. Confirmed nonanswers receive a fixed zero on each criterion for comparisons. These zeros are recorded separately from the 1–10 judge ratings and excluded from rating stability analyses.

New plans use V4 with the lean-peer/v2 protocol. Frozen lean-peer/v1 plans retain [V1](judge-system.v1.zh.txt), [V2](judge-system.v2.zh.txt) or [V3](judge-system.v3.zh.txt) by exact prompt hash, the [original schema](judge-output.v1.schema.json) and their historical report format. The [V3 calibration guide](calibration-v3.zh.md) applies only to archived V3 runs. Use a fresh directory for a new rubric. Do not rescale old reviews or pool versions.

## Prepare a private archive

Use Python 3.11+ on a POSIX host. From the repository root, install the review dependency in your Python environment and run the offline tests.

~~~sh
python3 -m pip install -r harness/peer_review/requirements.txt
python3 -m unittest discover -s tests/peer_review
~~~

Keep the entire run under the ignored directory .runtime/lean-peer-3-v4. Populate source/index.json with a JSON array containing exactly one entry per selected task and solver. A typical entry has this shape.

~~~json
{
  "task": "probability/freedman-martingale-tail",
  "solver": "sol",
  "status": "submitted",
  "task_sha256": "<hash of public task.json>",
  "answer_sha256": "<hash of the original Task.lean>",
  "checks_sha256": "<hash of checks.json for those exact bytes>"
}
~~~

Place Task.lean and any checks.json under source/&lt;task&gt;/&lt;solver&gt;/. Hash the actual file bytes with SHA-256. Preserve the original grade or feedback receipt digest in the inventory. Before import, verify the receipt binds the exact task, answer and checks. The runner checks the inventory and declared file hashes. It cannot establish the provenance of an unauthenticated archive.

* Use **submitted** for the exact submitted file, including failed submissions. Use **draft** for the last recoverable substantive answer when there was no submission. Record the check number if the last saved check is a proxy. Never select the best draft or combine several versions.
* Use **no_answer** with a reason only after confirming that the attempt produced no effective Lean answer. Omit the answer file and digest. All three slots per judge are marked as unanswered. No API calls are made. The V4 report stores one `fixed_scores` map per cell, with no fabricated repeats or medians.
* Use **missing** with a reason when the archive or infrastructure leaves the answer uncertain. Omit the answer file and digest. The run remains incomplete until the inventory is resolved in a new directory.
* A real answer with no matching feedback still goes to the judge. Omit checks.json and its digest. Unavailable checks are reported as unknown.

For feedback, copy compiled and statement_matches as booleans, diagnostics as the original text and, when available, audit as the native target audit object. A failed compile leaves target matching unknown. Include audit_sha256 or diagnostics_sha256 to cross-check separate audit.json or diagnostics.txt files. The packet maps Body.lean and SubmissionBody.lean line numbers back to the original file after the import header. Inspect packets before disclosure. The path and identity filter catches common leaks but cannot guarantee anonymity or conceal coding style.

Only the public problem text, Foundation.lean, numbered target and candidate, and normalized checks reach the judge. Keep any archive paths, previous scores, author identities, reference solutions, prior reviews and provider credentials private. The local adapter receives the judge ID for routing. It must send only the supplied system and user messages to the provider.

## Plan, run and inspect

~~~sh
run=.runtime/lean-peer-3-v4
python3 -m harness.peer_review plan "$run"
python3 -m harness.peer_review run "$run" --adapter "$run/adapter.py" --limit 144
python3 -m harness.peer_review report "$run"
~~~

Only **run** sends requests. To select another matrix, pass the same --config path to plan and run. The plan binds the config, system prompt, schema, inventory and individual packet digests. Use a fresh directory if these change. The call limit applies to that invocation. A lock blocks accidental concurrent launches. The runner records a claim before dispatch, skips existing attempts by default, and pauses a judge after two consecutive invalid responses. Creating an empty STOP file in the run directory stops new dispatches while in-flight calls finish.

Run **report** to revalidate saved responses and generate report.md and report.json. During a run, **follow** refreshes them until the runner releases its lock. Each cell needs three valid responses to show ratings. Inspect attempts/ for an invalid response before adding --retry-invalid with an explicit call limit. This can incur additional costs. Interrupted claims remain marked started to avoid silent duplicate billing. Preserve these records and reconcile them against provider usage before scheduling any replacement. The run command exits with status 1 if any slot still needs a review or has a missing archive record.

### Adapter contract

The adapter is a local Python program. It reads one JSON object from stdin with judge, model, system, user, effort, max_tokens and timeout_seconds. It must send one text-only request, disable tools and conversation history, and emit one JSON object with content (the final JSON text) and meta. Report the actual HTTP status in http, requested model in model, actual model ID in returned, effort, max_tokens, finish (stop or completed), valid_transport and provider-reported token counts in in and out when available. Never echo credentials or private reasoning.

The [example adapter](adapter_example.py) targets HTTPS Chat Completions endpoints accepting the supplied thinking parameters. Configure the full endpoint and key in PEER_&lt;JUDGE&gt;_URL and PEER_&lt;JUDGE&gt;_KEY, using the uppercase judge alias. Adapt the transport to the actual provider protocol and preflight model identity, effort and output limits before sending any answer. The local pilot uses private provider adapters. Credentials, archives and individual reviews are excluded from Git.
