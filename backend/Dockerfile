FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System packages
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Project code (Saarathiaiproject, saarathiaiapp, manage.py, db.sqlite3, etc.)
COPY . .

EXPOSE 8000

# Run migrations, then start Gunicorn (collectstatic removed to avoid STATIC_ROOT error)
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn Saarathiaiproject.wsgi:application --bind 0.0.0.0:8000"]

CMD ["gunicorn", "Saarathiaiproject.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120", \
     "--workers", "2", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]

