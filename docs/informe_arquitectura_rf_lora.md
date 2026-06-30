# Informe técnico de arquitectura

## Simulador RF LoRa con DEM para la zona de Lerma, Estado de México

### Resumen ejecutivo

El sistema desarrollado corresponde a una plataforma de simulación radioeléctrica para redes LoRa sobre topografía real, implementada sobre una arquitectura web Flask + Python con procesamiento geoespacial local. El propósito del sistema es estimar cobertura, enlaces backbone, conectividad de nodos abonados y perfiles de terreno entre estaciones base, utilizando un Modelo Digital de Elevaciones (DEM) del Continuo de Elevaciones Mexicano 4.0 de INEGI.

La arquitectura se diseñó bajo criterios de modularidad, trazabilidad de cálculo y extensibilidad hacia modelos de propagación más sofisticados. En su estado actual, el sistema incorpora tres niveles de modelado:

1. Modelado geométrico y geoespacial basado en GeoTIFF.
2. Modelado radioeléctrico basado en presupuesto de enlace, pérdida por espacio libre, log-distance, sensibilidad LoRa dinámica y aproximaciones terrain-aware de Longley-Rice e ITU-R P.1812.
3. Modelado operativo de red con nodos base, backbone y abonados, persistencia local de nodos editables y análisis de enlaces punto a punto.

Desde una perspectiva de ingeniería aplicada, el valor central de la solución no reside únicamente en desplegar polígonos o celdas de cobertura, sino en vincular explícitamente relieve, línea de vista, primera zona de Fresnel, pérdidas del canal y jerarquía topológica de la red dentro de una misma cadena de cálculo reproducible.

### Alcance técnico del sistema

El simulador fue concebido como una herramienta de análisis preliminar para planeación de infraestructura LoRa en escenarios rurales y suburbanos. Su alcance actual permite:

- estimar potencia recibida por punto de grilla;
- clasificar cobertura en categorías operativas;
- verificar línea de vista entre transmisor y receptor;
- detectar invasión parcial o total de la primera zona de Fresnel;
- evaluar enlaces backbone entre nodos base;
- calcular perfiles longitudinales de terreno con muestreo coherente con la resolución del DEM;
- persistir nodos y parámetros geométricos de forma estable;
- mover nodos directamente en el mapa mediante arrastre;
- calcular sensibilidad operativa a partir de `SF`, `BW` y figura de ruido;
- comparar modelos FSPL, log-distance, FSPL + terrain, Longley-Rice aproximado e ITU-R P.1812 aproximado.

No obstante, debe subrayarse que esta etapa corresponde a un modelo de ingeniería conceptual de alto valor exploratorio, más no a un sistema todavía calibrado para certificación de campo o validación final de disponibilidad.

### Principios de arquitectura

La arquitectura fue guiada por cinco principios explícitos:

1. Separación de responsabilidades entre interfaz, lógica de aplicación, dominio RF y capa de datos.
2. Trazabilidad matemática del cálculo de cobertura y enlaces.
3. Persistencia de estado operativo para continuidad de trabajo.
4. Preparación para sustitución incremental de modelos simplificados por modelos de mayor rigor.
5. Reproducibilidad computacional de escenarios.

Estos principios son relevantes porque evitan una deriva frecuente en prototipos GIS-RF: crecer en funcionalidad visual sin una base analítica clara ni un desacoplamiento suficiente entre modelos y presentación.

### Arquitectura general

La solución se organiza en cuatro capas principales.

#### 1. Capa de presentación

Implementada con HTML, CSS y JavaScript nativo sobre Leaflet. Esta capa concentra:

- mapa base OpenStreetMap;
- visualización de cobertura como celdas rasterizadas en GeoJSON;
- edición de nodos por pestañas;
- visualización diferenciada de enlaces backbone y acceso;
- inspector inferior con pestañas para punto, enlace, perfil, nodos y red;
- perfil backbone generado sobre SVG.

Su función no es solo representar resultados, sino operar como una consola de inspección RF que permite observar simultáneamente geometría, jerarquía de nodos, estado de enlace y atributos de potencia.

#### 2. Capa de aplicación web

Implementada en Flask. Esta capa expone endpoints REST para:

- obtener nodos persistidos;
- guardar nodos editados;
- recalcular cobertura y enlaces;
- calcular perfiles longitudinales entre dos puntos.

Flask se utiliza aquí como orquestador transaccional entre la interfaz y el dominio RF. En otras palabras, no realiza el modelado físico en sí mismo, pero coordina la serialización de entradas, la invocación de módulos de cálculo y la entrega de resultados geoespaciales listos para consumo frontend.

#### 3. Capa de dominio RF

Implementada en módulos Python especializados:

- `rf/propagation.py`
- `rf/lora.py`
- `rf/link_budget.py`
- `rf/terrain.py`
- `rf/los.py`
- `rf/fresnel.py`
- `rf/clutter.py`
- `rf/simulation.py`

La descomposición modular no es cosmética. Cada módulo encapsula una familia de funciones con semántica física bien delimitada: propagación, presupuesto de enlace, muestreo del relieve, línea de vista, zona de Fresnel, clutter y simulación consolidada. Esta decisión reduce acoplamiento y simplifica la futura sustitución de modelos.

#### 4. Capa de datos

Integra:

- DEM GeoTIFF del Estado de México;
- nodos persistidos en GeoJSON local;
- resultados de cobertura exportables en GeoJSON.

La elección de GeoJSON como formato operativo de nodos y resultados permite mantener una compatibilidad inmediata con ecosistemas GIS, herramientas de depuración y flujos de interoperabilidad externos.

### Modelo de datos de nodos y semántica topológica

Se definieron tres roles operativos:

#### Base / nodo principal

Corresponde al gateway principal y al punto de integración con el sistema de información. Emite cobertura y participa en enlaces backbone.

#### Base / nodo backbone

Corresponde a estaciones repetidoras o de extensión de alcance. Emite cobertura y participa en enlaces backbone y enlaces hacia abonados.

#### Abonado

Corresponde a nodos terminales de adquisición de datos. No emiten cobertura de red en el modelo actual; se evalúan respecto de la mejor base disponible.

Esta distinción es metodológicamente importante porque evita tratar toda la red como un conjunto homogéneo de transmisores. En sistemas LoRa reales, la lógica operacional depende de la función de cada nodo dentro de la topología y no solo de sus coordenadas.

### Flujo funcional de simulación

El flujo operativo del sistema es el siguiente:

1. Se cargan nodos persistidos desde `nodes_working.geojson`.
2. El usuario edita nodos, incorpora nuevos nodos o arrastra nodos directamente sobre el mapa.
3. El frontend persiste el conjunto de nodos en archivo local.
4. El backend recalcula la cobertura para nodos base.
5. El backend calcula enlaces nodo a nodo.
6. El backend evalúa el estado individual de cada nodo respecto de la red.
7. El frontend actualiza mapa, inspector y perfil backbone.

Este flujo puede entenderse como una secuencia cerrada de edición, persistencia, simulación, inspección y refinamiento. Tal secuencia es adecuada para trabajo iterativo de diseño de red en gabinete.

### Cadena de cálculo radioeléctrico

El modelado vigente integra varias etapas encadenadas:

1. Determinación geométrica de la distancia entre nodos o entre nodo y celda de análisis.
2. Evaluación de pérdida de trayecto mediante FSPL, log-distance, Longley-Rice aproximado o ITU-R P.1812 aproximado.
3. Cálculo de perfil longitudinal sobre el DEM.
4. Verificación de visibilidad óptica.
5. Evaluación de obstrucción de Fresnel.
6. Aplicación de penalización por terreno.
7. Aplicación de clutter categórico.
8. Cálculo de sensibilidad LoRa por `SF/BW/NF`.
9. Consolidación del presupuesto de enlace y potencia recibida.
10. Clasificación operativa de cobertura o estado del enlace.

La relevancia de esta cadena reside en que ninguna capa conceptual se calcula de forma aislada. La potencia recibida final es resultado de la interacción entre distancia, relieve, entorno y margen.

### Modelado de propagación implementado

#### Pérdida en espacio libre

Se utiliza como referencia la pérdida por espacio libre:

```math
L_{FSPL}=32.44+20\log_{10}(f_{MHz})+20\log_{10}(d_{km})
```

Esta formulación es adecuada como línea base de comparación y como condición mínima de atenuación en ausencia de obstrucciones relevantes.

#### Modelo log-distance

Para escenarios más degradados se emplea:

```math
L(d)=L(d_0)+10n\log_{10}\left(\frac{d}{d_0}\right)+X_\sigma
```

Donde `n` depende del entorno:

- abierto: 2.2
- rural: 2.6
- suburbano: 3.0
- urbano: 3.5
- vegetación: 3.8
- obstruido: 4.0

Este modelo introduce una representación más realista del decaimiento con distancia para entornos no ideales, aunque todavía simplificada respecto de modelos empíricos de mayor granularidad.

#### Presupuesto de enlace

La potencia recibida se calcula mediante:

```math
P_r=P_t+G_t+G_r-L_{path}-L_{cables}-L_{clutter}-L_{terrain}-M_{fade}
```

Este formalismo permite descomponer el problema en pérdidas físicas, pérdidas de entorno y margen de robustez. El presupuesto de enlace constituye la pieza articuladora del sistema, ya que resume en una sola magnitud observable el efecto combinado de todos los subsistemas de cálculo.

#### Sensibilidad LoRa por SF/BW

La sensibilidad dejó de tratarse como un valor fijo. El sistema calcula el umbral operativo a partir del ancho de banda, la figura de ruido y el SNR mínimo asociado al Spreading Factor:

```math
N=-174+10\log_{10}(BW_{Hz})+NF
```

```math
S_{LoRa}=N+SNR_{min}(SF)
```

Con la configuración inicial `SF12`, `BW = 125 kHz` y `NF = 6 dB`, la sensibilidad calculada es aproximadamente `-137 dBm`. Al cambiar `SF`, `BW` o figura de ruido en la interfaz, el frontend actualiza el valor mostrado y el backend lo recalcula antes de ejecutar cobertura, enlaces y evaluación individual.

#### Longley-Rice e ITU-R P.1812 aproximados

El motor incorpora dos modos avanzados como aproximaciones terrain-aware. No son implementaciones normativas completas, porque todavía no incluyen todos los parámetros de clima, refractividad, porcentajes temporales/locales y difracción detallada. En esta etapa aprovechan la cadena DEM + LOS + Fresnel para producir escenarios más conservadores.

```math
L_{LR}\approx L_{FSPL}+L_{dist}(n,d)+L_{terrain}-H_{corr}
```

```math
L_{P1812}\approx L_{FSPL}+L_{clutter}+0.85L_{terrain}+L_{dist}(d)-H_{corr}
```

En estos modos, la penalización de terreno se integra dentro de la pérdida de trayecto para evitar doble conteo dentro del presupuesto de enlace.

#### Interpretación del margen

El margen de desvanecimiento implementado en esta etapa opera como una reserva fija de robustez. En términos de arquitectura RF, esto equivale a admitir incertidumbre residual del canal, de la instrumentación y de la variabilidad espacial que el modelo simplificado aún no resuelve explícitamente.

### Modelado de terreno

El DEM constituye el insumo primario para el modelado longitudinal. La arquitectura actual ya no utiliza una cantidad fija de muestras para el perfil. En su lugar, deriva la resolución espacial efectiva a partir del raster y ajusta el espaciamiento del muestreo conforme al tamaño nativo de celda.

Esto es fundamental para evitar dos errores metodológicos comunes:

1. submuestreo del relieve;
2. sobreinterpretación del perfil por sobremuestreo artificial.

Para el DEM cargado del proyecto, la resolución estimada es del orden de 15 m, coherente con el CEM 4.0. Esta decisión alinea el perfil de análisis con el poder resolutivo del insumo topográfico disponible.

### Perfil longitudinal backbone

El sistema implementa un perfil longitudinal entre dos nodos base con:

- distancia acumulada;
- elevación del terreno;
- altura de la recta LOS;
- frontera crítica del 60% de la primera zona de Fresnel;
- detección de obstrucciones LOS;
- detección de invasión de Fresnel;
- clearance mínimo;
- identificación del primer punto de obstrucción.

La primera zona de Fresnel se estima mediante:

```math
r_1=\sqrt{\frac{\lambda d_1d_2}{d_1+d_2}}
```

donde:

```math
\lambda=\frac{c}{f}
```

Donde:

- `lambda` es la longitud de onda;
- `d1` y `d2` son las distancias parciales a cada extremo.

Más que un accesorio visual, el perfil backbone opera como instrumento diagnóstico. Permite distinguir si la degradación del enlace proviene de distancia excesiva, bloqueo geométrico, invasión parcial de Fresnel o una combinación de los anteriores.

### Criterio de obstrucción

El modelo usa tres niveles de penalización por terreno:

- LOS despejado: `L_terrain = 0 dB`
- Fresnel obstruido: `L_terrain = 10 dB`
- NLOS por terreno: `L_terrain = 25 dB`

Este enfoque es apropiado para una primera fase de ingeniería conceptual, aun cuando no sustituye modelos completos de difracción ni de propagación irregular. Su utilidad reside en traducir de manera operativa la geometría del relieve a una penalización directamente integrable al presupuesto de enlace.

### Clutter

El sistema ya incorpora clutter categórico simplificado:

- abierto: 0 dB
- rural: 3 dB
- suburbano: 10 dB
- urbano: 18 dB
- vegetación: 15 dB
- urbano denso: 25 dB

Sin embargo, desde el punto de vista de arquitectura RF, el clutter todavía opera como una penalización semiestática asociada al nodo. En una segunda fase debería migrarse a una capa espacial de uso de suelo o cobertura vegetal por celda. Ese salto sería particularmente relevante en Lerma, donde coexistencia de zonas urbanizadas, corredores industriales, vegetación y relieve puede inducir heterogeneidad local significativa.

### Clasificación de cobertura

La clasificación operacional se determina por potencia recibida:

- fuerte: `Pr >= -100 dBm`
- buena: `-115 dBm <= Pr < -100 dBm`
- media: `-125 dBm <= Pr < -115 dBm`
- débil: `-135 dBm <= Pr < -125 dBm`
- marginal: `sensibilidad <= Pr < -135 dBm`
- fuera: `Pr < sensibilidad`

Esta clasificación no debe leerse solo como un gradiente visual, sino como una capa de decisión operacional para priorizar emplazamientos, identificar huecos de servicio y discriminar trayectos con riesgo de disponibilidad insuficiente.

### Persistencia y arrastre de nodos

Uno de los elementos más relevantes de la arquitectura actual es la persistencia de estado operativo. Los nodos editados o arrastrados sobre el mapa ya no dependen únicamente de una sesión de navegador; se guardan en el archivo:

`data/nodes/nodes_working.geojson`

Este mecanismo permite:

- continuidad de trabajo;
- trazabilidad de cambios;
- reproducibilidad de simulaciones;
- preparación para migrar posteriormente a una base de datos.

El arrastre directo se implementó en la capa Leaflet. Al presionar un marcador, se desactiva temporalmente el arrastre del mapa, se actualizan las coordenadas del nodo durante el movimiento, y al soltar se ejecuta:

1. actualización del `FeatureCollection` en memoria;
2. persistencia mediante `POST /api/nodes`;
3. recálculo de cobertura y enlaces mediante `POST /api/simulate`;
4. refresco de editor, pestañas, mapa e inspector.

Desde el punto de vista metodológico, esta persistencia es indispensable para reconstruir escenarios, comparar configuraciones y documentar decisiones de diseño.

### Endpoints principales

#### `GET /api/nodes`

Devuelve el conjunto de nodos persistido.

#### `POST /api/nodes`

Guarda de forma permanente el `FeatureCollection` de nodos.

#### `POST /api/simulate`

Ejecuta:

- cobertura por celdas;
- enlaces entre nodos;
- evaluación individual de nodos.

#### `POST /api/profile`

Calcula el perfil backbone entre dos puntos con resolución adaptativa basada en DEM.

La separación entre estos endpoints favorece desacoplamiento funcional. La persistencia de nodos, la simulación de cobertura y el perfil longitudinal no se encuentran embebidos en una única transacción monolítica, lo que mejora observabilidad y mantenibilidad.

### Estrategia de validación recomendada

Para llevar esta arquitectura hacia un nivel de investigación experimental más robusto, se recomienda una validación en cuatro etapas:

1. Verificación geométrica de coordenadas, alturas y coherencia del DEM.
2. Contraste de perfiles backbone con observación cartográfica y reconocimiento de campo.
3. Medición de RSSI y SNR en puntos de control para comparar contra `Pr` estimada.
4. Ajuste iterativo de clutter, margen y exponente `n` a partir de evidencia empírica.

Este procedimiento permitiría transitar del uso exploratorio al uso calibrado, sin necesidad de reestructurar el sistema completo.

### Limitaciones actuales

Las principales limitaciones de la arquitectura vigente son:

- el clutter aún no es espacial por celda;
- el margen aún no es probabilístico ni dependiente de disponibilidad objetivo;
- la sensibilidad LoRa ya depende de `SF`, `BW` y figura de ruido, pero aún requiere calibración con mediciones reales de RSSI/SNR;
- la difracción aún se aproxima mediante penalizaciones discretas derivadas de LOS/Fresnel;
- Longley-Rice e ITU-R P.1812 existen como aproximaciones terrain-aware, no como implementaciones normativas completas.

Estas limitaciones no invalidan el sistema, pero sí delimitan con claridad el tipo de inferencia que puede extraerse de él en la etapa actual.

### Consideraciones de extensibilidad

La arquitectura actual ya está preparada para evolucionar hacia:

- calibración de sensibilidad dinámica LoRa por `SF`, `BW`, figura de ruido y medición de campo;
- mapas espaciales de clutter;
- difracción por filo de cuchillo;
- Longley-Rice completo;
- ITU-R P.1812 completo;
- persistencia en base de datos;
- refinamiento del arrastre con snapping, historial de cambios y deshacer;
- exportación de resultados hacia flujos externos de análisis GIS.

La fortaleza del diseño reside precisamente en que estas expansiones pueden incorporarse por sustitución incremental de módulos, sin exigir rediseño completo de la interfaz o del contrato de datos.

### Evaluación técnica

Desde una perspectiva de investigación aplicada, el sistema se encuentra en una fase funcional intermedia: suficientemente completo para análisis exploratorio y planeación preliminar de red, pero todavía simplificado para estudios de validación final.

Su mayor fortaleza es la integración consistente entre geografía, topografía y presupuesto de enlace dentro de una arquitectura modular y trazable.

Su principal limitación actual es que el modelo de clutter y de margen todavía no es completamente espacial ni probabilístico.

En términos prácticos, el simulador ya puede sustentar decisiones preliminares sobre emplazamiento, jerarquía backbone y zonas potenciales de servicio, siempre que los resultados se interpreten como una aproximación físicamente razonada y no como una predicción cerrada de desempeño.

### Conclusión

La arquitectura construida es técnicamente sólida para un MVP de simulación RF LoRa con terreno real. El sistema no solo calcula cobertura superficial, sino que ya incorpora una cadena de modelado que enlaza:

- DEM de referencia;
- perfiles longitudinales;
- presupuesto de enlace;
- clasificación de cobertura;
- enlaces backbone;
- persistencia operativa de nodos.

Esto lo convierte en una base adecuada para investigación aplicada, validación experimental y expansión hacia modelos radioeléctricos de mayor rigor.
