# Guía para subir el proyecto a Git

Esta guía deja la carpeta lista para versionarse sin subir archivos temporales, entornos locales ni salidas generadas.

## 1. Revisa qué se va a subir

```bash
git status
```

Si todavía no existe repositorio:

```bash
git init
```

## 2. Archivos que sí conviene subir

- `app.py`
- `config.py`
- `requirements.txt`
- `README.md`
- `.gitignore`
- `rf/`
- `static/css/`
- `static/js/`
- `templates/`
- `docs/`
- `data/nodes/nodes_example.geojson`

## 3. Archivos que normalmente no conviene subir

- `.venv/`
- `__pycache__/`
- `*.pyc`
- `.DS_Store`
- `static/output/coverage.geojson`
- DEM GeoTIFF pesados en `data/dem/`
- archivos temporales o exportaciones locales

El `.gitignore` del proyecto ya cubre estos casos.

## 4. Sobre el DEM

El archivo `15_México_r15m_v4.tif` puede ser grande. Para Git público o privado normal, es mejor no subirlo directamente.

Opciones:

- dejar instrucciones para descargarlo,
- usar Git LFS si realmente necesitas versionarlo,
- mantenerlo fuera del repo y copiarlo localmente a `data/dem/`.

Si decides usar Git LFS:

```bash
git lfs install
git lfs track "data/dem/*.tif"
git add .gitattributes
```

## 5. Primer commit

```bash
git add .
git commit -m "Version inicial del simulador RF LoRa"
```

## 6. Subir a un repositorio remoto

Crea primero el repositorio en GitHub, GitLab o Bitbucket. Luego:

```bash
git branch -M main
git remote add origin <URL_DEL_REPOSITORIO>
git push -u origin main
```

## 7. Verificación rápida antes de subir

```bash
python3 -m py_compile app.py rf/*.py
```

Después ejecuta localmente:

```bash
source .venv/bin/activate
flask --app app run
```

Abre `http://127.0.0.1:5000` y revisa que el mapa cargue y que la simulación responda.
