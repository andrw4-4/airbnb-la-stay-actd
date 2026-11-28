# Regla de clasificación de precios · Regla TEC con zonas K-means

**Equipo LA LA Stay · Uniandes (Andrés Arismendi, Daniel Babativa)**
Datos: anuncios **diarios y activos** de anfitriones con 1–2 anuncios en Los Ángeles (Inside Airbnb, septiembre 2026), 7.327 anuncios.

---

## 1. Qué clasifica la regla

Cada anuncio se ubica en una de las **3 categorías del Project Charter**, comparando su precio por noche con la **mediana de anuncios similares**:

| Precio del anuncio vs. mediana de similares | Categoría |
|---|---|
| Más de 10 % por debajo | **Opportunity to Charge More** |
| Entre −10 % y +10 % | **Competitive** |
| Más de 10 % por encima | **Too High** |

La idea y los umbrales son los del TEC. Lo que cambia es **cómo se definen los anuncios similares**.

---

## 2. El problema de la regla original

El TEC define como similares a los anuncios con el **mismo vecindario + tipo de propiedad + habitaciones + huéspedes**, y exige al menos 5. Si no los hay, compara con la mediana de todo el vecindario.

- Hay **210 vecindarios**: el más grande (Long Beach) tiene solo el 7,8 % de los anuncios, y los 10 primeros suman el 29 %.
- Al exigir que coincidan las 4 variables, el grupo típico tiene **2 anuncios**. Solo el **21 %** de los anuncios tiene 5 o más comparables exactos en entrenamiento.
- El **79 % restante** se compara con la mediana de todo su vecindario, es decir, una habitación privada termina comparada contra casas completas.

Las variables que eligió el TEC son las correctas: tamaño, tipo y ubicación son las que más explican el precio (sección 5). El problema es que el vecindario fragmenta demasiado los grupos.

---

## 3. La regla propuesta

### Paso 1 · Zonas de mercado con K-means
Se aplica **K-means sobre la latitud y longitud** de los anuncios de entrenamiento para dividir la ciudad en **k zonas** (k ≈ 10). Las zonas reemplazan a los 210 vecindarios: agrupan anuncios cercanos, sin depender de límites administrativos de tamaños muy distintos.

### Paso 2 · Segmento del anuncio (tipo × tamaño)
| Tipo | Habitaciones |
|---|---|
| Entire home · Entire guesthouse · Entire rental unit · Entire guest suite · Otro completo · Habitación privada o compartida | 0–1 · 2 · 3 · 4 o más |

### Paso 3 · Comparables y precio de referencia
- **Comparables** = anuncios de entrenamiento de la **misma zona y el mismo segmento**.
- **Precio de referencia** = **mediana** del precio por noche de esos comparables.
- Si el grupo tiene **menos de 10 anuncios**, se usa la mediana del segmento en toda la ciudad.

### Paso 4 · Clasificación (regla del TEC)
```
ratio = precio actual / precio de referencia

ratio < 0,90           →  Opportunity to Charge More
0,90 ≤ ratio ≤ 1,10    →  Competitive
ratio > 1,10           →  Too High
```

Lo que ve el anfitrión: *"Te comparamos con [casas de 2 habitaciones] de tu zona. Precio de referencia: $X. Rango competitivo: $0,9·X – $1,1·X."*

### Anuncio nuevo
1. Su ubicación asigna la zona: `kmeans.predict(latitud, longitud)`. Si no hay dirección, se usa el centro de su vecindario.
2. Su tipo y número de habitaciones asignan el segmento.
3. Se toma la mediana del grupo y se aplica el paso 4.

Datos obligatorios: ubicación (o vecindario), tipo de propiedad, habitaciones y precio actual. Los anuncios con 28 noches mínimas o más tienen precio mensual y **quedan fuera del alcance** de la regla.

---

## 4. Cómo se elige k

Con los datos de **entrenamiento y validación** (la prueba se usa una sola vez, al final):

1. **Método del codo** (inercia) y **coeficiente de silueta** del K-means geográfico, para k entre 6 y 20.
2. **ANOVA de la ocupación** entre las 3 categorías: se elige el k cuyas alertas mejor separen la ocupación (mayor η²).
3. Restricción: la gran mayoría de los grupos zona × segmento debe tener al menos 10 anuncios, para que la mediana sea estable.

---

## 5. Cómo se valida

En los datos **no existe una etiqueta con el "precio correcto"**. Una accuracy alta solo mostraría que un clasificador copia la regla (el árbol del TEC da 100 % por eso). La validación externa es la **ocupación estimada de los últimos 12 meses**, que la regla no usa:

> Si un anuncio está "Too High", debería ocuparse **menos** que uno "Competitive".

Pruebas sobre la ocupación por categoría:
- **ANOVA de Welch** (varianzas distintas entre grupos) y **Kruskal-Wallis** (sin suponer normalidad).
- **η²**: qué porcentaje de la variación de la ocupación explica la categoría. Con miles de datos cualquier diferencia sale significativa, por eso se reporta el tamaño del efecto y no solo el valor p.
- **Tukey**: qué pares de categorías son diferentes.

### Resultados preliminares (anuncios de prueba)
| Regla | Anuncios con comparables suficientes | Ocupación mediana Opp / Comp / High (noches/año) | η² ocupación |
|---|---|---|---|
| Original del TEC | 21 % (≥ 5 exactos) | 132 / 144 / 108 | 0,020 |
| K-means con todas las características juntas | 100 % | ~130 / ~135 / ~105 | 0,004 – 0,013 |
| **Zonas K-means (k = 10) × tipo × habitaciones** | **96 % (≥ 10)** | **137 / 144 / 96** | **0,027** |

> Estos números se calcularon sobre la prueba solo para comparar ideas. En el notebook, k se elige con validación y la prueba se usa una sola vez.

- La cobertura pasa del **21 % al 96 %**: casi ningún anuncio se compara con propiedades de otro tipo o tamaño.
- Las alertas **separan mejor la ocupación**: los "Too High" se ocupan ~48 noches menos al año que los "Competitive".
- Usar K-means con **todas** las características no funciona para clasificar: la ubicación se diluye entre muchas variables. Por eso K-means se usa **solo para las zonas**.

---

## 6. Por qué zonas y no todas las variables del modelo

- Según el ANOVA de cada variable, el precio depende de **tamaño, tipo y ubicación**. Huéspedes, habitaciones y baños miden casi lo mismo (cada uno solo explica ~45 % del log-precio, pero su aporte único es de 0,2 a 1,1 %). El vecindario (6,3 %) y el tipo (4,1 %) son los que más información propia aportan.
- La regla se mantiene **interpretable**: el anfitrión entiende con quién se le compara.
- Las variables de **demanda** (reseñas, disponibilidad, ocupación) **no se usan** para definir la referencia: dañan la clasificación (la referencia absorbería justo lo que la alerta debe detectar) y además son las que se usan para validar.

---

## 7. Limitaciones

- **"Opportunity to Charge More" no queda demostrada:** esos anuncios se ocupan igual que los competitivos. La ocupación no permite saber si podrían cobrar más sin perder reservas, así que esta alerta es **orientativa**.
- **La ocupación es estimada** por Inside Airbnb a partir de las reseñas, no son reservas reales. También depende de factores que el precio no captura (fechas bloqueadas por el anfitrión, temporada, antigüedad del anuncio).
- **El efecto es pequeño** (η² ≈ 3 %): el precio es solo uno de los factores de la ocupación.
- **El ±10 % viene del Project Charter**; con la misma validación (ANOVA de ocupación) se puede calibrar otra banda.
- Las estimaciones **no garantizan** reservas ni ingresos.

---

## 8. Relación con la red neuronal (reto, Etapa 4b)

El reto pide a Uniandes **modelos de clasificación con redes neuronales** y una **búsqueda amplia de hiperparámetros**. Las categorías de esta regla sirven como **etiquetas** para entrenar la red de clasificación (variables del anuncio + precio actual → Opportunity / Competitive / Too High). Se reportan accuracy, precision, recall, F1 y matriz de confusión, como pide el charter, junto con la advertencia de que la red aprende a reproducir la regla. La validación de fondo sigue siendo el ANOVA de ocupación.
