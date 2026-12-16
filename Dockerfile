FROM python:3.14-slim

LABEL authors="Nikiforos Rodopoulos"

ENV FLASK_HOST=0.0.0.0

WORKDIR /auth_flask

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "auth_flask:app"]
