# Modelos serializados

Modelos **ya entrenados** que carga la API (el tablero no entrena nada al arrancar).
Los genera la sección 10 del notebook `04-modelos/LA_LA_Stay_.ipynb`.

| Archivo | Qué es | Sección del notebook |
|---|---|---|
| `red_precio.keras` + `prep_precio.joblib` | Red neuronal de regresión (precio recomendado) y su preprocesador | 7.3 |
| `ridge_tec.joblib` | Modelo TEC: Ridge con log(precio) | 7.2 |
| `tec_comparables.csv` + `tec_vecindarios.csv` | Regla original del TEC: medianas por vecindario + tipo + habitaciones + huéspedes | 9.1 |
| `kmeans_zonas.joblib` | Zonas de mercado K-means (k = 10) sobre latitud y longitud | 9.2 |
| `mercado_zonas.csv` + `medianas_segmento.csv` | Medianas por zona × segmento y por segmento (regla del TEC con zonas) | 9.2 |
| `red_top.keras` + `prep_top.joblib` + `zona_encoder.joblib` + `precio_scaler.joblib` | Red neuronal TOP y las transformaciones de sus entradas | 9.6 |
| `red_nota.keras`, `red_ocupacion.keras` | Redes internas de nota y noches reservadas al año | 9.5 |
| `info_modelos.json` | Variables de entrada, valores válidos, valores por defecto y métricas | 10 |
