FROM python:3.12-slim

WORKDIR /app

# Install runtime deps explicitly so the image doesn't depend on packaging
# the project itself (keeps the build context minimal and cache-friendly).
RUN pip install --no-cache-dir \
    "fastapi>=0.110" "uvicorn[standard]>=0.29" "pydantic>=2.6"

COPY app ./app

ENV SHRINK_DB=/data/shrink.db
VOLUME ["/data"]
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
