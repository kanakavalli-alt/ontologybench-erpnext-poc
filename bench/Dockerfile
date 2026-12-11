# OntologyBench harness (Linux-only: fcntl, process groups) + Claude Code CLI for the T2 answering agent.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates git ripgrep \
 && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
 && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
RUN npm install -g @anthropic-ai/claude-code && claude --version
COPY harness-requirements.txt /tmp/req.txt
RUN pip install --no-cache-dir -r /tmp/req.txt scipy
RUN useradd -m -u 1000 bench
USER bench
WORKDIR /poc
ENV EOB_DATA_DIR=/poc/data/OntologyBench-Data \
    EOB_GOLD_DIR=/poc/data/OntologyBench-Data/gold-ontology \
    EOB_T2_DATA_DIR=/poc/data/OntologyBench-Data/downstream \
    EOB_EVAL_META_DIR=/poc/data/OntologyBench-Data/evaluation \
    EOB_LAKE_DIR=/poc/data/eob-lake \
    EOB_T1_DIR=/poc/runs/t1 \
    EOB_T1_HOME=/poc/runs/.home \
    PYTHONPATH=/poc/vendor/OntologyBench/harness
