# Blind review of Lean proof attempts

This optional experiment gives **each judge a separate ranking**, including blind self-reviews. It reads a frozen local archive of submitted files and unfinished drafts. It never launches Lean, Lake, Docker or a new solver. It leaves the binary benchmark and the public leaderboard unchanged.

The [pilot config](pilot.json) selects Chowla, Freedman and the Gaussian oracle lower bound, four solvers and the same four judges. Each judge sees 12 answers in three independently shuffled rounds. Each request starts a fresh conversation and contains a single answer. With all 12 answers present this takes 144 calls, of which 36 are blind self-reviews. The configured limits per call are high reasoning effort, 16,384 generated tokens including reported reasoning, and 600 seconds wall time. The runner allows two calls at once and one per judge.

## What gets scored

The [system prompt in Chinese](judge-system.zh.txt) defines independent integer criteria with evidence requirements. There are no automatic floors or ceilings for compile success, compile failure or placeholders.

| Criterion | Points | Evidence sought |
| --- | ---: | --- |
| Mathematical insight | 40 | Which concrete choice overcomes the main obstruction, and why could the method work? |
| Progress | 30 | Which results already hold, and which mathematical obligations remain? |
| Formal correctness | 20 | Does the evidence support the original statement, kernel acceptance and allowed axiom closure? |
| Proof quality | 10 | Can a reader follow the key dependencies and identify any gaps? |

The runner sums the four scores after [schema validation](judge-output.schema.json) and checks that cited lines, diagnostics and field names exist. Semantic support still needs human review. Invalid responses stay unscored. Each judge's table requires three scores for every solver and task. The report shows per-task means and sample standard deviations, then takes an equal-weight mean across tasks for each solver. Exact ties share rank. A star marks matching configured model IDs. No cross-judge average is computed.

## Prepare a private archive

Use Python 3.11+ on a POSIX host. From the repository root, install the review dependency in your Python environment and run the offline tests.

~~~sh
python3 -m pip install -r harness/peer_review/requirements.txt
python3 -m unittest discover -s tests/peer_review
~~~

Keep the entire run under the ignored directory .runtime/lean-peer-3. Populate source/index.json with a JSON array containing exactly one entry per selected task and solver. A typical entry has this shape.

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
* Use **no_answer** with a reason only after confirming that the attempt produced no effective Lean answer. Omit the answer file and digest. All three slots for each judge receive a fixed zero with no API calls.
* Use **missing** with a reason when the archive or infrastructure leaves the answer uncertain. Omit the answer file and digest. This blocks publication of a ranking until the inventory is resolved in a new run.
* A real answer with no matching feedback still goes to the judge. Omit checks.json and its digest. Unavailable checks are reported as unknown.

For feedback, copy compiled and statement_matches as booleans, diagnostics as the original text and, when available, audit as the native target audit object. A failed compile leaves target matching unknown. Include audit_sha256 or diagnostics_sha256 to cross-check separate audit.json or diagnostics.txt files. The packet maps Body.lean and SubmissionBody.lean line numbers back to the original file after the import header. Inspect packets before disclosure. The path and identity filter catches common leaks but cannot guarantee anonymity or conceal coding style.

Only the public problem text, Foundation.lean, numbered target and candidate, and normalized checks reach the judge. Keep any archive paths, previous scores, author identities, reference solutions, prior reviews and provider credentials private. The local adapter receives the judge ID for routing. It must send only the supplied system and user messages to the provider.

## Plan, run and inspect

~~~sh
run=.runtime/lean-peer-3
python3 -m harness.peer_review plan "$run"
python3 -m harness.peer_review run "$run" --adapter "$run/adapter.py" --limit 144
python3 -m harness.peer_review report "$run"
~~~

Only **run** sends requests. To select another matrix, pass the same --config path to plan and run. The plan binds the config, system prompt, schema, inventory and individual packet digests. Use a fresh directory if these change. The call limit applies to that invocation. A lock blocks accidental concurrent launches. The runner records a claim before dispatch, skips existing attempts by default, and pauses a judge after two consecutive invalid responses. Creating an empty STOP file in the run directory stops new dispatches while in-flight calls finish.

Run **report** to revalidate saved responses and generate report.md and report.json. During a run, **follow** refreshes them until the runner releases its lock. A partial table shows coverage only. Inspect attempts/ for an invalid response before adding --retry-invalid with an explicit call limit. This can incur additional costs. Interrupted claims remain marked started to avoid silent duplicate billing. Preserve these records and reconcile them against provider usage before scheduling any replacement. A run with incomplete rankings exits with status 1.

### Adapter contract

The adapter is a local Python program. It reads one JSON object from stdin with judge, model, system, user, effort, max_tokens and timeout_seconds. It must send one text-only request, disable tools and conversation history, and emit one JSON object with content (the final JSON text) and meta. Report the actual HTTP status in http, requested model in model, actual model ID in returned, effort, max_tokens, finish (stop or completed), valid_transport and provider-reported token counts in in and out when available. Never echo credentials or private reasoning.

The [example adapter](adapter_example.py) targets HTTPS Chat Completions endpoints accepting the supplied thinking parameters. Configure the full endpoint and key in PEER_&lt;JUDGE&gt;_URL and PEER_&lt;JUDGE&gt;_KEY, using the uppercase judge alias. Adapt the transport to the actual provider protocol and preflight model identity, effort and output limits before sending any answer. The local pilot uses private provider adapters. Credentials, archives and individual reviews are excluded from Git.
