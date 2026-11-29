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
cd 06-despliegue/api/lalastay-api && pip install -r requirements.txt && pytest && python -m uvicorn app.main:app --port 8001
cd 06-despliegue/dash/app && pip install -r requirements.txt && python app.py
```

## Endpoints de la API (`/api/v1`)
| Método | Ruta | Qué responde |
|---|---|---|
| GET | `/health` | Estado de la API y archivos de modelos cargados |
| GET | `/opciones` | Vecindarios, tipos de propiedad, servicios y valores por defecto |
| POST | `/precio` | Precio por noche con los dos modelos: Modelo Andes (red neuronal, recomendado) y Modelo TEC (Ridge) |
| POST | `/alerta` | Opportunity to Charge More / Competitive / Too High con la regla del TEC con zonas K-means |
| POST | `/alerta-tec` | La misma alerta con la regla original del TEC (vecindario + tipo + habitaciones + huéspedes) |
| POST | `/top` | Probabilidad de ser TOP, nota y noches reservadas esperadas |
| POST | `/camino-top` | Servicios que, agregados uno a uno, más acercan el apto a TOP |
| POST | `/evaluar` | Todo lo anterior en una llamada (la usa el tablero) |

Los modelos se cargan de `api/lalastay-api/modelos/`, que genera la sección 10 del notebook `04-modelos/LA_LA_Stay_.ipynb`.

## Probar en Windows sin Docker
Doble clic en `correr_local.bat`: abre la API y el tablero en dos ventanas e instala lo que falte.

## Estado
- [x] Estructura, Dockerfiles, API y tablero
- [x] Modelos exportados desde `04-modelos` a `api/lalastay-api/modelos/`
- [x] Endpoints de predicción y pruebas (`pytest`)
- [x] Tablero de 5 pestañas: Inicio, Mercado y precios, ¿Qué mueve el precio?, Desempeño de los modelos y Simulador
- [ ] Despliegue en EC2 y pantallazos (IP pública, IP privada y usuario de AWS visibles)
