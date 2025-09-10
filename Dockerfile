FROM python:3.10-slim

# variables de entorno para evitar buffering y reducir capas
ENV PYTHONUNBUFFERED=1

# Instalar dependencias del sistema necesarias para mysqlclient / bcrypt
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    default-libmysqlclient-dev \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar requirements (mejor uso de cache)
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copiar el resto del proyecto
COPY . .

# Exponer el puerto que usa tu app
EXPOSE 3002

# Comando por defecto
CMD ["python", "app.py"]