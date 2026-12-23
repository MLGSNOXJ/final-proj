FROM python:3.12-slim
WORKDIR /service
ENV PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 api
COPY --chown=root:api . .
RUN chmod -R g+rX app migrations tests alembic.ini
USER api
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0"]
