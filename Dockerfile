FROM python:3.11-slim

WORKDIR /app

ENV FLASK_RUN_HOST=0.0.0.0

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY init_db.py app.py archivo.html ./
RUN python init_db.py

EXPOSE 5000

CMD ["python", "app.py"]