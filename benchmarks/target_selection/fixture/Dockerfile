FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV BACKEND=sqlite
ENV DB_PATH=/var/lib/router/state.db
ENV ENABLE_LEGACY_XML=0
CMD ["python", "-m", "service"]
