FROM python:3.12-slim

RUN pip install --no-cache-dir "python-telegram-bot[socks]==21.10" psutil docker

WORKDIR /app
COPY bot.py .

CMD ["python", "-u", "bot.py"]
