# 06 · Despliegue y mantenimiento

El tablero se despliega en **AWS EC2** con **dos contenedores Docker**, igual que en el Taller 12:

| Contenedor | Carpeta | Puerto | Qué hace |
|---|---|---|---|
| API (FastAPI + uvicorn) | `api/` | 8001 | Carga los modelos serializados de `api/lalastay-api/modelos/` y responde las predicciones |
| Tablero (Dash + gunicorn) | `dash/` | 8050 | Interfaz para el anfitrión; pide las predicciones a la API |

## Lanzar el tablero desde el repositorio

1. **Instancia EC2:** Ubuntu Server 24.04, t3.small o mayor (TensorFlow necesita más de 1 GB de RAM), 20 GB de disco. Use el nombre del grupo como prefijo de los recursos.
2. **Grupo de seguridad:** abrir TCP 22 (SSH), 8001 (API) y 8050 (tablero).
3. **Conectarse e instalar Docker** (pasos del Taller 12):
   ```bash
   ssh -i llave.pem ubuntu@IP_PUBLICA
   sudo apt-get update && sudo apt-get install -y ca-certificates curl gnupg
   # agregar el repositorio de Docker e instalar docker-ce (ver Taller 12)
   ```
4. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/andrw4-4/airbnb-la-stay-actd.git
   cd airbnb-la-stay-actd/06-despliegue
   ```
5. **API:**
   ```bash
   sudo docker build -t lalastay-api:latest ./api
   sudo docker run -d --restart unless-stopped --name lalastay-api -p 8001:8001 -e PORT=8001 lalastay-api
   ```
   Verificar en `http://IP_PUBLICA:8001/docs`.
6. **Tablero:**
   ```bash
   sudo docker build -t lalastay-dash:latest ./dash
   sudo docker run -d --restart unless-stopped --name lalastay-dash -p 8050:8050 \
       -e PORT=8050 -e API_URL=IP_PUBLICA -e API_PORT=8001 lalastay-dash
   ```
   Abrir `http://IP_PUBLICA:8050`. El encabezado muestra si la API está conectada.
7. **Registros:** `sudo docker logs -f lalastay-api` y `sudo docker logs -f lalastay-dash`.

`--restart unless-stopped` hace que los contenedores vuelvan a arrancar si la instancia se reinicia.

## Probar localmente (sin AWS)
```bash
cd 06-despliegue/api/lalastay-api && pip install -r requirements.txt && pytest && uvicorn app.main:app --port 8001
cd 06-despliegue/dash/app && pip install -r requirements.txt && python app.py
```

## Estado
- [x] Estructura, Dockerfiles y esqueleto de API y tablero
- [ ] Exportar los modelos desde `04-modelos` a `api/lalastay-api/modelos/`
- [ ] Endpoints de predicción en la API
- [ ] Formularios y gráficas del tablero
- [ ] Despliegue en EC2 y pantallazos (IP pública, IP privada y usuario de AWS visibles)
