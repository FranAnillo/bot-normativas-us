FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY menu_us.py bienvenida.jpg ollama_us.py revision.py consultas.py recuperar.py bot.py base_datos.py catalogo.json actualizar.py ./
USER 10001
CMD ["python", "bot.py"]
