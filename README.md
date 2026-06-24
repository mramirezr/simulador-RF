# Simulador RF LoRa

Aplicación en Flask para estimar cobertura RF/LoRa sobre la zona de Lerma, Estado de México. El sistema usa nodos en GeoJSON, un DEM GeoTIFF del INEGI cuando está disponible, modelos de pérdida de trayectoria y una interfaz Leaflet para editar nodos, recalcular cobertura y revisar enlaces.

## Capacidades principales

- Mapa web con Leaflet para visualizar cobertura, enlaces y nodos.
- Creación, edición, eliminación y arrastre de nodos sobre el mapa.
- Persistencia de nodos editados en `data/nodes/nodes_working.geojson`.
- Cálculo de sensibilidad LoRa a partir de `SF`, `BW` y figura de ruido.
- Clasificación de cobertura por potencia recibida: excelente, buena, débil y no utilizable.
- Modelos de propagación: `fspl`, `fspl_terrain`, `log_distance`, `longley_rice` e `itu_p1812`.
- Evaluación de línea de vista, despeje de Fresnel y penalización básica por terreno.
- Perfil longitudinal para enlaces backbone entre nodos base.
- Modo de cobertura optimizado: la grilla calcula intensidades sin perfil DEM por celda para acelerar el cálculo.

## Estructura del proyecto

```text
rf_lora_simulator/
├── app.py                         # Endpoints Flask
├── config.py                      # Rutas y parámetros por defecto
├── requirements.txt               # Dependencias Python
├── README.md                      # Guía principal
├── data/
│   ├── dem/                       # DEM GeoTIFF local, no recomendado para Git si es pesado
│   └── nodes/                     # Nodos GeoJSON
├── docs/
│   ├── modelos_rf.md              # Documentación técnica de modelos
│   └── guia_git.md                # Preparación para subir a Git
├── rf/                            # Motor RF y terreno
├── static/
│   ├── css/
│   ├── js/
│   └── output/                    # GeoJSON generado por simulación
└── templates/
```

## Instalación local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
flask --app app run --debug
```

Abre `http://127.0.0.1:5000`.

## Datos requeridos

### DEM

Ruta esperada:

```text
data/dem/15_México_r15m_v4.tif
```

Si ese archivo no existe, el sistema busca el primer `*.tif` dentro de `data/dem/`. Si no puede cargar DEM o falta `rasterio`, el simulador sigue funcionando con elevación `0 m` y muestra una advertencia.

Por tamaño, normalmente conviene no subir el DEM a Git. Guarda en Git solo una nota o instrucciones de descarga, y conserva el `.tif` localmente.

### Nodos

- Base inicial: `data/nodes/nodes_example.geojson`
- Archivo editable de trabajo: `data/nodes/nodes_working.geojson`

El simulador crea o actualiza el archivo de trabajo al editar nodos desde la interfaz.

## Endpoints

### `GET /`

Interfaz principal.

### `GET /api/nodes`

Devuelve los nodos activos.

### `POST /api/nodes`

Guarda una colección GeoJSON de nodos.

### `POST /api/simulate`

Calcula cobertura, enlaces y evaluación individual de nodos.

Campos principales:

```json
{
  "frequency_mhz": 915,
  "spreading_factor": 12,
  "bandwidth_khz": 125,
  "noise_figure_db": 6,
  "rx_height_m": 1.5,
  "model": "fspl_terrain",
  "grid_resolution_m": 500,
  "grid_radius_cells": 20,
  "max_radius_km": 10,
  "fade_margin_db": 10,
  "nodes": []
}
```

### `POST /api/profile`

Genera perfil longitudinal entre dos puntos, con LOS y Fresnel.

```json
{
  "tx": [-99.511, 19.285],
  "rx": [-99.461, 19.329],
  "tx_height_m": 10,
  "rx_height_m": 1.5,
  "frequency_mhz": 915
}
```

## Modelos RF

La explicación completa está en `docs/modelos_rf.md`.

Resumen:

- `fspl`: pérdida en espacio libre.
- `fspl_terrain`: FSPL más clutter, fade margin y penalización por LOS/Fresnel.
- `log_distance`: pérdida log-distance con exponente por ambiente.
- `longley_rice`: aproximación terrain-aware inspirada en Longley-Rice, no una implementación normativa completa.
- `itu_p1812`: aproximación inspirada en ITU-R P.1812, no una implementación completa de la recomendación.

## Rendimiento

La cobertura de grilla evita calcular un perfil DEM completo por cada celda porque eso multiplica miles de lecturas de terreno. En la configuración actual, la capa de intensidades usa distancia, modelo de pérdida, clutter y presupuesto de enlace. Los enlaces punto a punto, el estado de nodos y el perfil backbone mantienen muestreo detallado de terreno con LOS/Fresnel.

Para acelerar aún más:

- Sube `grid_resolution_m` si no necesitas detalle fino.
- Baja `grid_radius_cells` o `max_radius_km`.
- Usa menos nodos emisores cuando estés explorando.
- Evita recalcular mientras haces muchos cambios pequeños; guarda cuando tengas una posición aproximada.

## Preparación para Git

Consulta `docs/guia_git.md`. El proyecto incluye `.gitignore` para excluir `.venv`, cachés, salidas generadas y DEM pesados.

Flujo básico:

```bash
git init
git add .
git commit -m "Version inicial del simulador RF LoRa"
git branch -M main
git remote add origin <URL_DEL_REPOSITORIO>
git push -u origin main
```
