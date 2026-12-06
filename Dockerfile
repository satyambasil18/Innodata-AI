FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/taskforge
COPY . .
RUN pip install --no-cache-dir -e . pytest "harbor==0.25.*"
ENTRYPOINT ["taskforge"]
CMD ["--help"]
