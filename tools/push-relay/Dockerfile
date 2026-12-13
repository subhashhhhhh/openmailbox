FROM python:3.14-slim
WORKDIR /relay
COPY relay.py .
ENV PYTHONUNBUFFERED=1 RELAY_CONFIG=/config/config.json
USER nobody
CMD ["python", "-I", "relay.py"]
