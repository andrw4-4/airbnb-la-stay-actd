# 05 · Diseño y desarrollo del tablero

- `mockup.png`: diseño inicial (wireframe) de las 5 pestañas y los principios de diseño.
- `pantallazos/`: capturas del tablero desarrollado, una por pestaña.
- Las fuentes del tablero están en `06-despliegue/dash/app/` (son las que se empaquetan en el contenedor).

**Usuario:** anfitrión con 1–2 anuncios en Los Ángeles (Project Charter).
**Gran idea:** le decimos qué precio cobrar, si su precio está bien frente a anuncios parecidos de su zona y qué le falta para ser un anuncio TOP.

| Pestaña | Pregunta que responde | Contenido |
|---|---|---|
| Inicio | ¿Qué encontramos y qué puedo hacer aquí? | Portada con el mapa de LA hecho con los anuncios, 3 hallazgos y accesos directos |
| Mercado y precios | ¿Cuánto se cobra, dónde y cuándo hay más demanda? | Filtros (zona K-means o vecindario, hasta 3 para comparar, tipo, habitaciones, precio); indicadores; mapa; histograma; bigotes por tipo; precio por habitaciones; ocupación por alerta; reseñas por mes y disponibilidad de los próximos 12 meses |
| ¿Qué mueve el precio? | ¿Qué características se asocian con un precio más alto? | Mapa de calor de correlaciones; efecto de cada variable según el Ridge; dispersión con mediana; precio mediano por zona × tipo |
| Desempeño de los modelos | ¿Qué tan bien funcionan los modelos con anuncios que nunca vieron? | Modelo Andes (red) vs Modelo TEC (Ridge); cascada del R²; real vs predicho; error por rango; regla original del TEC vs zonas K-means; ROC y matriz de confusión de TOP |
| Simulador | ¿Qué precio cobro? ¿Mi precio está bien? ¿Qué me falta para ser TOP? | Apto nuevo o publicado; elegir modelo (Andes, TEC o ambos) y regla de alerta (K-means, TEC o ambas); camino a TOP |

**Principios de diseño** (*Storytelling with Data*, clase de visualización): títulos que cuentan el hallazgo, contexto en gris y un solo color para lo importante, sin grillas ni bordes, etiquetas directas, barras desde 0, sin gráficos de pastel, 3D ni doble eje, y alertas con color + ícono + texto.
