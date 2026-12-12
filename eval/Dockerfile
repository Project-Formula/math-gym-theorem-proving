ARG BASE_IMAGE
FROM ${BASE_IMAGE}
RUN apt-get update && apt-get install -y --no-install-recommends python3 git ca-certificates libgmp10 libatomic1 && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends ripgrep && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends curl zstd && rm -rf /var/lib/apt/lists/*
ENV PATH="/opt/lean/bin:${PATH}" PYTHONPATH="/opt/math-gym" PYTHONDONTWRITEBYTECODE="1" LEAN_NUM_THREADS="2"
WORKDIR /work
COPY harness /opt/math-gym/harness
COPY data /opt/math-gym/tasks
COPY protocol /opt/math-gym/eval
LABEL org.math-gym.component="lean-core-evaluation"
ENTRYPOINT ["python3", "-m", "harness.lean_tasks.eval_worker"]
