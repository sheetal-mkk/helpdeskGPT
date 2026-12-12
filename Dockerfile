# HelpDeskGPT in a box: one command to run the lab anywhere Docker runs.
#
# Build:      docker build -t helpdeskgpt .
# Fake AI:    docker run --rm -e LLM_PROVIDER=fake helpdeskgpt
# With Ollama on your laptop (Ollama must be running):
#             docker run --rm -v ${PWD}/results:/app/results helpdeskgpt
# Chat:       docker run --rm -it helpdeskgpt python app.py
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# Build the knowledge base inside the image (also downloads the small embedding model once).
RUN python ingest.py

# Inside Docker, "localhost" is the container itself. This points at Ollama on your laptop.
ENV OLLAMA_HOST=http://host.docker.internal:11434

# Default: a quick eval (2 tries per question). Override by adding your own command.
CMD ["python", "eval.py", "--runs", "2"]
