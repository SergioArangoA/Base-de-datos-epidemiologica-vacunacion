# Contenedor de Python para correr los scripts de la Entrega 2 sin instalar nada en Windows.
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
# PyTorch solo CPU (evita descargar las librerias de GPU, que pesan varios GB)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

# Jupyter para el notebook experimento_rag.ipynb (capa aparte: no obliga a reinstalar lo anterior)
RUN pip install --no-cache-dir jupyterlab

CMD ["python", "--version"]
