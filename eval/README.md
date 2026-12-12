# Run Math Gym

Run these commands from the repository root with Python 3.11+, Docker, Git, curl, and a tar implementation that supports zstd. The proof containers target Linux amd64. For published timings, record the host architecture and any emulation used.

## 1. Prepare Lean and Mathlib

The networked setup fetches the pinned toolchain and dependencies once. The solver and judge run offline after setup.

~~~sh
python3 -m scripts.evaluate fetch --output .runtime/cache
python3 -m scripts.evaluate prepare \
  --output .runtime/release \
  --dependencies .runtime/cache/dependencies \
  --toolchain .runtime/cache/toolchain
python3 -m scripts.evaluate build --release .runtime/release
python3 -m scripts.evaluate bootstrap --release .runtime/release --output .runtime/cache
python3 -m scripts.evaluate doctor --release .runtime/release --output .runtime/doctor
~~~

If you already have the exact Linux Lean toolchain and the complete pinned Mathlib cache, use those paths in the prepare command. You can then build the images and run the doctor without fetching the dependencies again. The doctor checks Lean and whether each Docker image contains the judge-only statement files.

The [frozen task manifest](../tasks/manifest.json) records the 15 task IDs and exact hashes of the evaluated packets. Folder-level background notes are for readers. The harness sends only the files listed in each packet's manifest to the prover.

## 2. Run an attempt

Copy the [model example](model.example.json) into .runtime/model.json and set the model ID, the provider API root, and the name of the environment variable containing your key. Use the [custom adapter example](adapter.example.json) and [adapter script](member-adapter.example.py) for a provider with a different response format. The host controller calls the provider, while the public container runs the Lean tools with networking disabled. Set credentials in the host environment.

~~~sh
python3 -m scripts.evaluate run \
  --release .runtime/release \
  --model .runtime/model.json \
  --task combinatorics/chowla-residue-sumsets \
  --output .runtime/run
~~~

Omit the task flag to assign all 15 problems. The controller records the task and environment hashes, model settings, returned model IDs, token and tool counts, elapsed time and terminal outcome. Keep raw provider traces and credentials outside any shared results. To try a proof manually, start from the task's frozen Task.lean and retain its original Foundation.lean and locked dependencies.

## 3. Grade and collect

Place each proof under submissions/<task-id>/Task.lean. The independent judge checks the submitted bytes against the pinned public foundation and the [separately frozen theorem statement](../tasks/private/). The public image has no judge files.

~~~sh
python3 -m scripts.evaluate grade \
  --release .runtime/release \
  --submissions .runtime/run/submissions \
  --output .runtime/run/grading

python3 -m scripts.evaluate collect \
  --release .runtime/release \
  --run .runtime/run \
  --output .runtime/summary.json
~~~

The grade command returns 0 when every task in the release has an accepted proof, 1 when any task is missing or rejected, and 2 for grading infrastructure errors. For a single-task run, read that task's entry in the result JSON. The collector uses the assignment recorded by the run. For an audited result, keep the judgment from the same frozen release together with its run ledger and original submitted file.

## Environment versions

This release keeps all 15 historical public packets byte-for-byte, including their Lean declarations and dependency locks. Packaging all 15 in a standalone release produces a new environment identifier. Report that identifier for fresh runs. Historical scores retain the environments that produced them.
