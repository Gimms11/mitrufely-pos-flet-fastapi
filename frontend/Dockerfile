FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y libgtk-3-0 libx11-6 libgl1-mesa-glx && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "main.py"]
