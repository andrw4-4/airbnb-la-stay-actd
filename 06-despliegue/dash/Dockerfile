FROM python:3.12-slim

# Usuario sin privilegios que ejecuta el tablero
RUN adduser --disabled-password --gecos '' dash-user

# Directorio de trabajo
WORKDIR /opt/app

# Dependencias (se copian primero para aprovechar la caché de Docker)
COPY ./app/requirements.txt /opt/app/requirements.txt
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Código del tablero, estilos y datos resumidos
COPY ./app /opt/app/
RUN chmod +x /opt/app/run.sh && chown -R dash-user:dash-user ./

USER dash-user
# Puerto del tablero
EXPOSE 8050

# Al iniciar el contenedor se ejecuta run.sh (usa la variable PORT)
CMD ["bash", "./run.sh"]
