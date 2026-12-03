FROM apache/superset:6.0.0

USER root

# Install PostgreSQL driver into Superset virtual environment site-packages
RUN pip install --target /app/.venv/lib/python3.10/site-packages --no-cache-dir psycopg2-binary

USER superset

