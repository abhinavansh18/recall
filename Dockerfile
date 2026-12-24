FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY recall/*.py recall/
COPY web/index.html web/sample.json web/
USER 65532
EXPOSE 8000
CMD ["python","-m","uvicorn","recall.api:app","--host","0.0.0.0","--no-access-log"]
