#!/usr/bin/env bash
# Stage 4 environment: user space Java 17, PySpark and standalone
# Airflow, each in its own virtualenv so their pinned dependencies
# never fight the main project venv (.venv, which owns ingestion,
# the DuckDB warehouse and dbt).
#
# Run from the project root:  bash scripts/setup_stage4_env.sh
# Everything lands in gitignored folders: .tools/, .venv-spark/,
# .venv-airflow/. No system packages and no Docker needed.
set -euo pipefail
cd "$(dirname "$0")/.."

# Large downloads need a roomy temp dir; the build VM /tmp is a
# 512 MB tmpfs, which silently truncates the 317 MB PySpark sdist.
export TMPDIR="${TMPDIR:-$PWD/.tools/tmp}"
mkdir -p "$TMPDIR" .tools

# 1. Temurin Java 17 JRE (user space, for PySpark)
if ! ls -d .tools/jdk-*-jre >/dev/null 2>&1; then
  curl -sL -o "$TMPDIR/temurin17-jre.tar.gz" \
    "https://api.adoptium.net/v3/binary/latest/17/ga/linux/x64/jre/hotspot/normal/eclipse"
  tar -xzf "$TMPDIR/temurin17-jre.tar.gz" -C .tools
fi
export JAVA_HOME="$PWD/$(ls -d .tools/jdk-*-jre | head -1)"
"$JAVA_HOME/bin/java" -version

# 2. PySpark 3.5.6 in .venv-spark
if [ ! -x .venv-spark/bin/python ]; then
  python3 -m venv .venv-spark
fi
.venv-spark/bin/pip install --upgrade pip
.venv-spark/bin/pip install "pyspark==3.5.6"
.venv-spark/bin/python -c "import pyspark; print('pyspark', pyspark.__version__)"

# 3. Apache Airflow 2.10.5 in .venv-airflow, with the official
#    constraints file for this Python version
if [ ! -x .venv-airflow/bin/python ]; then
  python3 -m venv .venv-airflow
fi
PYVER="$(.venv-airflow/bin/python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
curl -sL -o "$TMPDIR/airflow-constraints.txt" \
  "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-${PYVER}.txt"
.venv-airflow/bin/pip install --upgrade pip
.venv-airflow/bin/pip install "apache-airflow==2.10.5" \
  --constraint "$TMPDIR/airflow-constraints.txt"
.venv-airflow/bin/airflow version

echo "Stage 4 environment ready."
echo "Spark:   JAVA_HOME=$JAVA_HOME .venv-spark/bin/python spark/spark_gold_aggregates.py"
echo "Airflow: AIRFLOW_HOME=\$PWD/.airflow .venv-airflow/bin/airflow db migrate"
