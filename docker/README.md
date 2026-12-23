# Docker layer

`docker-compose.yml` defines the server-based development stack:
PostgreSQL 16 as the warehouse database and Apache Airflow 2.10
(webserver, scheduler, init) running the project DAG.

Honest status: **Docker is not installed in the build VM**
(`docker: command not found`), so the compose stack has not been
started there. In Stage 4 (15 December 2026) the compose file was
parsed as YAML and checked structurally (4 services, postgres:16 and
apache/airflow:2.10.3 images), and the same DAG was run for real
under standalone Airflow 2.10.5 instead: recorded run, all 6 tasks
success, webserver /health answering HTTP 200. See
`docs/stage4_run.md`. Starting the compose stack itself remains a
job for a machine with Docker.
