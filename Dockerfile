# Usa una imagen base con Python 3.10 o superior
FROM python:3.10-slim

# Configura el directorio de trabajo
WORKDIR /app

# Copia todos los archivos del proyecto al contenedor
COPY . /app

# Actualiza pip y las herramientas relacionadas
RUN pip install --upgrade pip setuptools wheel

RUN pip install --no-cache-dir -r requirements.txt --timeout 1200


# Instala las dependencias especificadas en requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Define el comando de inicio del contenedor
CMD ["python", "bot.py"]
