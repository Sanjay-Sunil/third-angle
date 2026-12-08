# Third Angle live factory API -- Hugging Face Docker Space.
# Same system packages as the judge image (../Dockerfile) so renders stay byte-identical.
FROM python:3.11-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends libcairo2 fonts-liberation fontconfig \
 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY thirdangle ./thirdangle
RUN pip install --no-cache-dir . fastapi==0.115.* "uvicorn[standard]==0.32.*"
COPY app.py ./
USER user
EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]
