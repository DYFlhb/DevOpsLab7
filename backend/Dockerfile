FROM python:3.12
WORKDIR /app
RUN pip install pdm
COPY pyproject.toml pdm.lock README.md ./
COPY src ./src
RUN pdm install --prod
ENV PATH="/app/.venv/bin:$PATH"
ENTRYPOINT ["python", "-m", "user_backend"]
