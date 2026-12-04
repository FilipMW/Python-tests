FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir "fastapi==0.115.*" "uvicorn[standard]==0.34.*"
COPY main.py shop.py ./
EXPOSE 8001
# One worker on purpose: raise it (and the container's CPU limit) to see how scaling changes results.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
