# Modelos RF implementados

Este documento describe los modelos que usa el simulador y cómo están implementados en el código. La intención es dejar claro qué calcula el sistema actualmente y qué partes son aproximaciones de planeación.

## Flujo general de cálculo detallado

Para enlaces, estado de nodos y perfil backbone:

1. Se calcula la distancia geodésica entre transmisor y receptor con `pyproj.Geod`.
2. Se toma la altura de antena TX/RX y el ambiente del nodo.
3. Se obtiene un perfil del DEM cuando hay terreno disponible.
4. Se evalúa línea de vista y despeje de la primera zona de Fresnel.
5. Se calcula pérdida de trayectoria con el modelo seleccionado.
6. Se calcula potencia recibida:

```text
Pr = Ptx + Gtx + Grx - path_loss - cable_loss - clutter_loss - terrain_loss - fade_margin
```

7. Se clasifica la cobertura con una escala práctica de potencia recibida en dBm.

## Sensibilidad LoRa y clasificación

Implementación: `rf/lora.py`

La sensibilidad se calcula con:

```text
N = -174 + 10 log10(BW_Hz) + NF
S = N + SNR_min(SF)
```

Donde:

- `BW_Hz` es el ancho de banda en Hz.
- `NF` es la figura de ruido.
- `SNR_min(SF)` viene de una tabla típica por spreading factor.

Esta sensibilidad alimenta cobertura, enlaces y estado individual de nodos. La interfaz clasifica la potencia recibida con una escala práctica en dBm:

```text
excelente / muy fuerte: -30 a -60 dBm
bueno / confiable:      -61 a -90 dBm
débil:                  -91 a -120 dBm
no utilizable:          < -120 dBm
```

Se conserva además el margen `Pr - sensibilidad` como dato de inspección para entender qué tan lejos está el enlace del umbral de recepción configurado.

## FSPL

Implementación: `rf/propagation.py`

Modelo:

```text
FSPL = 32.44 + 20 log10(f_MHz) + 20 log10(d_km)
```

Uso:

- Sirve como pérdida base en espacio libre.
- No incorpora terreno por sí mismo.
- En el presupuesto final sí se pueden sumar clutter, margen y pérdidas externas según el flujo elegido.

## FSPL + terrain

Implementación: `rf/simulation.py` y `rf/propagation.py`

Este modo usa FSPL como pérdida de trayectoria base, pero agrega una penalización por terreno en el presupuesto de enlace:

```text
LOS despejado: 0 dB
Fresnel obstruido: 10 dB
NLOS: 25 dB
```

Además suma pérdida por ambiente desde `rf/clutter.py` y margen de desvanecimiento (`fade_margin_db`).

Es el modo recomendado para una primera lectura rápida con DEM, porque mantiene una lógica simple y explicable.

## Log-distance

Implementación: `rf/propagation.py`

Modelo:

```text
L(d) = L(d0) + 10 n log10(d / d0) + sigma
```

El exponente `n` depende del ambiente:

```text
abierto: 2.2
rural: 2.6
suburbano: 3.0
urbano: 3.5
vegetación: 3.8
obstruido: 4.0
```

Este modelo es útil cuando se quiere representar un ambiente promedio sin depender tanto del detalle del perfil topográfico.

## Longley-Rice aproximado

Implementación: `rf/propagation.py`

El modo `longley_rice` no es una implementación completa del modelo ITM/Longley-Rice. Es una aproximación de planeación que combina:

- FSPL como pérdida base.
- Término adicional por distancia y ambiente.
- Penalización por obstrucción LOS/Fresnel.
- Corrección por altura de antenas.

La función usa:

```text
base_loss + distance_excess + terrain_excess - height_correction
```

Debe interpretarse como una aproximación terrain-aware para comparar escenarios, no como resultado regulatorio o calibrado.

## ITU-R P.1812 aproximado

Implementación: `rf/propagation.py`

El modo `itu_p1812` tampoco implementa la recomendación completa. Usa una aproximación inspirada en sus ideas principales:

- FSPL como base.
- Pérdida por familia de clutter.
- Pérdida por difracción derivada del estado LOS/Fresnel.
- Término suave por distancia.
- Corrección por altura de antenas.

La función usa:

```text
base_loss + clutter_family_loss + diffraction_loss + distance_term - height_correction
```

Sirve para tener una lectura más conservadora en escenarios terrestres, manteniendo bajo el costo computacional.

## Línea de vista y Fresnel

Implementaciones:

- `rf/los.py`
- `rf/fresnel.py`
- evaluación rápida para cobertura en `rf/simulation.py`

La línea de vista se obtiene interpolando una recta entre altura total TX y altura total RX. Si el terreno supera esa recta, el punto queda bloqueado.

Fresnel calcula el radio de la primera zona:

```text
r = sqrt((lambda * d1 * d2) / (d1 + d2))
```

El simulador considera obstrucción si el terreno invade el 60% de despeje requerido.

## Optimización de cobertura

La cobertura de grilla no usa el perfil detallado de DEM para cada celda. Ese cálculo era el mayor cuello de botella porque una simulación de miles de puntos terminaba leyendo el DEM muchas veces por cada nodo transmisor.

Para acelerar el cálculo de intensidades percibidas, la capa de cobertura:

- calcula distancia geodésica entre nodo y celda,
- aplica el modelo de propagación seleccionado,
- suma clutter, pérdidas de cable y margen,
- clasifica cobertura contra la sensibilidad LoRa,
- reporta LOS/Fresnel como `No calculado` en el inspector de celdas.

El análisis detallado con terreno se conserva en:

- enlaces punto a punto,
- estado de nodos,
- perfil backbone.

Con esta separación la vista de cobertura sirve para explorar rápidamente intensidades, mientras que los enlaces y perfiles siguen mostrando la lectura topográfica fina.

## Limitaciones técnicas

- Los modelos `longley_rice` e `itu_p1812` son aproximaciones, no implementaciones normativas completas.
- La pérdida por clutter es una tabla fija por ambiente.
- No hay calibración con mediciones de campo.
- El DEM mejora la lectura del terreno, pero la precisión final depende de resolución, datum, calidad del archivo y altura real de antenas.
