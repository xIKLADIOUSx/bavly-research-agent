FROM node:24-slim AS library
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.2 /uv /usr/local/bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY --from=library /usr/local/bin/node /usr/local/bin/
COPY --from=library /app/node_modules node_modules
COPY src src
COPY app app
COPY mcp_servers mcp_servers
ENV PATH="/app/.venv/bin:$PATH"
CMD ["uvicorn","app.api:app","--host","0.0.0.0","--port","8117"]
