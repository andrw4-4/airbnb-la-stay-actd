# Datos del tablero

Tablas resumidas que genera la sección 10 del notebook `04-modelos/LA_LA_Stay_.ipynb`:

| Archivo | Contenido |
|---|---|
| `anuncios.csv` | Los 7.327 anuncios diarios y activos con sus 37 variables, precio, noches ocupadas, zona K-means, segmento, alerta, nota y TOP |
| `prueba_modelos.csv` | Predicciones de precio de cada modelo y alertas de cada regla en los 1.100 anuncios de prueba |
| `prueba_top.csv` | Probabilidad de TOP de la red y de la regresión logística en prueba |
| `camino_r2.csv` | R² del modelo original del TEC al modelo final (sección 8.5) |
| `efectos_ridge.csv` | Cambio % en el precio por cada variable según el Ridge con log(precio) |
| `resenas_mes.csv` | Reseñas por mes (de `reviews.csv.gz`) para la ciudad, cada zona y cada vecindario |
| `disponibilidad_mes.csv` | % de noches no disponibles en los próximos 12 meses (de `calendar.csv.gz`) |
