FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app

# src/ and README.md must precede `uv sync` — the project itself is
# installed via uv_build, which reads readme = "README.md" from pyproject.
COPY pyproject.toml uv.lock .python-version README.md ./
COPY src/ src/
RUN uv sync --locked --no-cache --no-dev

COPY corpus/ corpus/
COPY data/ data/

EXPOSE 8501

CMD ["uv", "run", "--locked", "--no-sync", "streamlit", "run", "src/app.py", \
     "--server.address=0.0.0.0", "--server.headless=true"]
