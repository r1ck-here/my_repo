# 1. Use lightweight Google-approved Python base image
FROM python:3.12-slim

# 2. Prevent Python from buffering stdout & writing .pyc
ENV PYTHONUNBUFFERED=1 \
    PTYHONDONTWRITEBYTECODE=1

# 3. Install OS dependencies (Git required for scanner_tools clone function)
RUN apt-get update && \
    apt-get install -y --no-install-recommends git ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# 4. Set the working directory
WORKDIR /app

# 5. Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copy your ADK framework and all your tools
COPY . .

# 7. Start the Headless Scanner directly
ENTRYPOINT ["python", "headless_scan.py"]

