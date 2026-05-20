# 1. Use lightweight Google-approved Python base image
FROM python:3.12-slim

# 2. Prevent Python from buffering stdout & writing .pyc
ENV PYTHONUNBUFFERED=1 \
    PTYHONDONTWRITEBYTECODE=1

# 3. Install OS dependencies (Make, Git and SSL certs)
RUN apt-get update && \
    apt-get install -y --no-install-recommends make git ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# 4. --- NEW: Auto-print the help menu when logging into bash! --
RUN echo "make help" >> /root/.bashrc

# 5. Set the working directory
WORKDIR /app

# 6. Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 7. Copy your ADK framework and all your tools
COPY . .

# 8. Set the port for the ADK Web Server
EXPOSE 8051

# 9. Start ChatUI via Makefile
CMD ["make", "run-ui"]
