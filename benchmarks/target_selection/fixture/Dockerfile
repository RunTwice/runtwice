FROM python:3.12-slim
WORKDIR /app
COPY . .
# Default production configuration uses SQLite durable state and disables legacy XML export.
ENV BACKEND=sqlite
ENV DB_PATH=/var/lib/router/state.db
ENV ENABLE_LEGACY_XML=0
CMD ["python", "-m", "service"]
