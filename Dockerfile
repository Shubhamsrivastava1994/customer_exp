# 1. Python ka light version use karein
FROM python:3.10-slim

# 2. Container ke andar folder banayein
WORKDIR /app

# 3. Zaroori system libraries install karein (agar excel ya imaging use ho rahi ho)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 4. requirements.txt copy karein aur libraries install karein
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Saara code container mein copy karein
COPY . .

# 6. Flask ko port 5000 par chalane ke liye expose karein
EXPOSE 5000

# 7. Gunicorn ke saath app start karein (Production ke liye best hai)
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]