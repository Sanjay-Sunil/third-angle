# Third Angle: reproducible environment for judges.
#   docker build -t thirdangle .
#   docker run --rm thirdangle            # generate -> gates + fault injection -> tests -> report (no model calls)
#   docker run --rm -v "$PWD/out:/app/out" thirdangle   # keep the generated set and report
FROM python:3.11-slim

# cairo renders the SVG drawings; Liberation Sans is the font the frozen datasets were rendered with
RUN apt-get update \
 && apt-get install -y --no-install-recommends libcairo2 fonts-liberation fontconfig \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY thirdangle ./thirdangle
RUN pip install --no-cache-dir -e ".[dev]"
COPY tests ./tests
COPY scripts ./scripts
COPY data ./data
COPY runs ./runs

CMD ["bash", "scripts/demo.sh"]
