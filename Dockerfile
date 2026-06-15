FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=sgce.settings

WORKDIR /app

COPY requirements.txt entrypoint.sh .
RUN pip install --no-cache-dir -r requirements.txt && chmod +x entrypoint.sh

COPY . .

RUN SECRET_KEY=build-only python manage.py collectstatic --noinput && \
    adduser --disabled-password --gecos "" django

USER django

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
CMD ["gunicorn", "sgce.wsgi:application", "-w", "4", "-b", "0.0.0.0:8000", "--access-logfile=-", "--error-logfile=-"]
