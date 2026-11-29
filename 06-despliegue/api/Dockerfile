FROM python:3.12-slim

# Usuario sin privilegios que ejecuta la API
RUN adduser --disabled-password --gecos '' api-user

# Directorio de trabajo
WORKDIR /opt/lalastay-api

# Dependencias (se copian primero para aprovechar la caché de Docker)
COPY ./lalastay-api/requirements.txt /opt/lalastay-api/requirements.txt
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Código de la API y modelos serializados
COPY ./lalastay-api /opt/lalastay-api/
RUN chmod +x /opt/lalastay-api/run.sh && chown -R api-user:api-user ./

USER api-user
# Puerto de la API
EXPOSE 8001

# Al iniciar el contenedor se ejecuta run.sh (usa la variable PORT)
CMD ["bash", "./run.sh"]
