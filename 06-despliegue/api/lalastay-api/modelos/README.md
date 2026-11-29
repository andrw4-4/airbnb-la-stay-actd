# Modelos serializados

Esta carpeta guarda los modelos **ya entrenados** que carga la API (el tablero no entrena nada al arrancar).
Los genera la sección de exportación del notebook `04-modelos/LA_LA_Stay_.ipynb`.

| Archivo | Qué es |
|---|---|
| `red_precio.keras` + `prep_precio.joblib` | Red neuronal de regresión (precio recomendado) y su preprocesador |
| `kmeans_zonas.joblib` + `medianas_zona_segmento.csv` | Zonas K-means y medianas para la regla del TEC con zonas |
| `red_top.keras` + `prep_top.joblib` | Red neuronal de clasificación TOP y su preprocesador |
| `red_nota.keras`, `red_ocupacion.keras` | Redes internas de nota y reservas esperadas |
| `info_modelos.json` | Variables de entrada, valores válidos y métricas |
