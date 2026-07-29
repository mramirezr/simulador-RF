from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

from config import (
    DEFAULT_COVERAGE_PATH,
    DEFAULT_DEM_PATH,
    DEM_UPLOAD_DIR,
    DEFAULT_NODES_PATH,
    DEFAULT_SIMULATION_PARAMS,
    WORKING_NODES_PATH,
)
from rf.fresnel import check_fresnel_clearance
from rf.lora import lora_sensitivity_dbm
from rf.los import check_line_of_sight
from rf.simulation import analyze_node_links, analyze_nodes_against_network, estimate_grid_point_count, simulate_coverage
from rf.terrain import load_dem, sample_profile


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 600 * 1024 * 1024
DEM = load_dem(DEFAULT_DEM_PATH)
MAX_ESTIMATED_GRID_POINTS = 2500
ALLOWED_DEM_EXTENSIONS = {".tif", ".tiff"}


def dem_metadata():
    return {
        "available": DEM.available,
        "warning": DEM.warning,
        "path": str(DEM.path) if DEM.path else None,
        "resolution_m": round(DEM.get_native_resolution_m(), 2) if DEM.available else None,
    }


def reload_dem(path: Path):
    global DEM
    previous_dataset = getattr(DEM, "dataset", None)
    DEM = load_dem(path)
    if previous_dataset is not None and previous_dataset is not DEM.dataset:
        try:
            previous_dataset.close()
        except Exception:
            pass
    return DEM


def replace_active_dem(candidate):
    global DEM
    previous_dataset = getattr(DEM, "dataset", None)
    DEM = candidate
    if previous_dataset is not None and previous_dataset is not DEM.dataset:
        try:
            previous_dataset.close()
        except Exception:
            pass
    return DEM


def is_base_node(feature: dict) -> bool:
    role = (feature.get("properties") or {}).get("role", "")
    return isinstance(role, str) and role.lower().startswith("base")


def read_geojson(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_geojson(path: Path, payload: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def get_active_nodes_path() -> Path:
    return WORKING_NODES_PATH if WORKING_NODES_PATH.exists() else DEFAULT_NODES_PATH


def ensure_working_nodes_file():
    if not WORKING_NODES_PATH.exists():
        write_geojson(WORKING_NODES_PATH, read_geojson(DEFAULT_NODES_PATH))


def get_nodes_payload():
    ensure_working_nodes_file()
    return read_geojson(get_active_nodes_path())


def validate_nodes_payload(payload: dict):
    if payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
        return False, "El archivo de nodos debe ser un FeatureCollection con una lista de features."

    for index, feature in enumerate(payload["features"]):
        if feature.get("type") != "Feature":
            return False, f"El elemento {index} no es un Feature válido."
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        coordinates = geometry.get("coordinates")
        if geometry.get("type") != "Point" or not isinstance(coordinates, list) or len(coordinates) != 2:
            return False, f"El nodo {index} debe tener geometría Point con [lon, lat]."
        if not properties.get("name"):
            return False, f"El nodo {index} debe incluir un nombre."
        if not properties.get("role"):
            return False, f"El nodo {index} debe incluir un rol."
    return True, None


def summarize_profile(profile, los_samples, fresnel_samples):
    min_los_clearance_m = None
    min_fresnel_clearance_m = None
    first_los_obstruction_distance_m = None
    first_fresnel_obstruction_distance_m = None

    for base, los_sample, fresnel_sample in zip(profile, los_samples, fresnel_samples):
        los_clearance = los_sample["los_height_m"] - base["elevation_m"]
        fresnel_clearance = los_sample["los_height_m"] - (
            base["elevation_m"] + (0.6 * fresnel_sample["fresnel_radius_m"])
        )

        if min_los_clearance_m is None or los_clearance < min_los_clearance_m:
            min_los_clearance_m = los_clearance
        if min_fresnel_clearance_m is None or fresnel_clearance < min_fresnel_clearance_m:
            min_fresnel_clearance_m = fresnel_clearance
        if los_sample["blocked"] and first_los_obstruction_distance_m is None:
            first_los_obstruction_distance_m = base["distance_m"]
        if fresnel_sample["blocked"] and first_fresnel_obstruction_distance_m is None:
            first_fresnel_obstruction_distance_m = base["distance_m"]

    return {
        "min_los_clearance_m": round(min_los_clearance_m or 0.0, 2),
        "min_fresnel_clearance_m": round(min_fresnel_clearance_m or 0.0, 2),
        "first_los_obstruction_distance_m": (
            round(first_los_obstruction_distance_m, 2) if first_los_obstruction_distance_m is not None else None
        ),
        "first_fresnel_obstruction_distance_m": (
            round(first_fresnel_obstruction_distance_m, 2)
            if first_fresnel_obstruction_distance_m is not None
            else None
        ),
    }


def merge_simulation_params(payload: dict | None):
    params = dict(DEFAULT_SIMULATION_PARAMS)
    if payload:
        params.update({key: value for key, value in payload.items() if value is not None})
    params["spreading_factor"] = int(params.get("spreading_factor", DEFAULT_SIMULATION_PARAMS["spreading_factor"]))
    params["bandwidth_khz"] = float(params.get("bandwidth_khz", DEFAULT_SIMULATION_PARAMS["bandwidth_khz"]))
    params["noise_figure_db"] = float(params.get("noise_figure_db", DEFAULT_SIMULATION_PARAMS["noise_figure_db"]))
    params["sensitivity_dbm"] = lora_sensitivity_dbm(
        params["spreading_factor"],
        params["bandwidth_khz"],
        params["noise_figure_db"],
    )
    if not payload or payload.get("max_radius_km") is None:
        grid_radius_cells = float(params.get("grid_radius_cells", 10.0))
        grid_resolution_m = float(params["grid_resolution_m"])
        params["max_radius_km"] = (grid_radius_cells * grid_resolution_m) / 1000.0
    return params


@app.get("/")
def index():
    return render_template(
        "index.html",
        default_params=DEFAULT_SIMULATION_PARAMS,
        dem_warning=DEM.warning,
        dem_path=str(DEM.path) if DEM.path else None,
    )


@app.get("/api/nodes")
def api_nodes():
    return jsonify(get_nodes_payload())


@app.get("/api/dem")
def api_dem():
    return jsonify(dem_metadata())


@app.post("/api/dem")
def api_upload_dem():
    uploaded_file = request.files.get("dem_file")
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify({"error": "Selecciona un archivo GeoTIFF válido."}), 400

    original_name = secure_filename(uploaded_file.filename)
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_DEM_EXTENSIONS:
        return jsonify({"error": "El DEM debe ser un archivo .tif o .tiff."}), 400

    DEM_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target_path = DEM_UPLOAD_DIR / f"uploaded_dem{suffix}"
    pending_path = DEM_UPLOAD_DIR / f"uploaded_dem.pending{suffix}"
    uploaded_file.save(pending_path)
    candidate = load_dem(pending_path)

    if not candidate.available:
        try:
            pending_path.unlink()
        except OSError:
            pass
        return jsonify({"error": candidate.warning or "No fue posible cargar el DEM.", "dem": dem_metadata()}), 400

    candidate_dataset = candidate.dataset
    candidate.dataset = None
    candidate_dataset.close()
    pending_path.replace(target_path)
    replace_active_dem(load_dem(target_path))

    return jsonify({"uploaded": True, "dem": dem_metadata()})


@app.post("/api/nodes")
def api_save_nodes():
    payload = request.get_json(silent=True) or {}
    is_valid, error_message = validate_nodes_payload(payload)
    if not is_valid:
        return jsonify({"error": error_message}), 400

    write_geojson(WORKING_NODES_PATH, payload)
    return jsonify(
        {
            "saved": True,
            "path": str(WORKING_NODES_PATH),
            "feature_count": len(payload["features"]),
        }
    )


@app.post("/api/simulate")
def api_simulate():
    payload = request.get_json(silent=True) or {}
    params = merge_simulation_params(payload)
    nodes = payload.get("nodes") or get_nodes_payload().get("features", [])
    coverage_nodes = [feature for feature in nodes if is_base_node(feature)] or nodes
    estimated_points = estimate_grid_point_count(
        coverage_nodes,
        max_radius_km=float(params["max_radius_km"]),
        grid_resolution_m=float(params["grid_resolution_m"]),
    )
    if estimated_points > MAX_ESTIMATED_GRID_POINTS:
        return jsonify(
            {
                "error": (
                    "La simulación solicitada es demasiado grande para este MVP. "
                    "Reduce el radio máximo o usa una resolución de grilla más gruesa."
                ),
                "meta": {
                    "estimated_points": estimated_points,
                    "max_estimated_points": MAX_ESTIMATED_GRID_POINTS,
                },
            }
        ), 400
    coverage = simulate_coverage(nodes, DEM, params)
    links = analyze_node_links(nodes, DEM, params)
    node_assessments = analyze_nodes_against_network(nodes, DEM, params)
    DEFAULT_COVERAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_COVERAGE_PATH.write_text(json.dumps(coverage, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonify(
        {
            "coverage": coverage,
            "links": links,
            "node_assessments": node_assessments,
            "meta": {
                "dem_available": DEM.available,
                "dem_warning": DEM.warning,
                "dem_path": str(DEM.path) if DEM.path else None,
                "feature_count": len(coverage["features"]),
                "estimated_points": estimated_points,
                "link_count": len(links["features"]),
                "node_assessment_count": len(node_assessments["features"]),
            },
        }
    )


@app.post("/api/profile")
def api_profile():
    payload = request.get_json(silent=True) or {}
    tx = payload.get("tx")
    rx = payload.get("rx")
    if not tx or not rx or len(tx) != 2 or len(rx) != 2:
        return jsonify({"error": "Se requieren coordenadas tx y rx válidas."}), 400

    tx_height_m = float(payload.get("tx_height_m", DEFAULT_SIMULATION_PARAMS["tx_height_m"]))
    rx_height_m = float(payload.get("rx_height_m", DEFAULT_SIMULATION_PARAMS["rx_height_m"]))
    frequency_mhz = float(payload.get("frequency_mhz", DEFAULT_SIMULATION_PARAMS["frequency_mhz"]))
    dem_resolution_m = DEM.get_native_resolution_m() if hasattr(DEM, "get_native_resolution_m") else 30.0
    sample_spacing_m = float(payload.get("sample_spacing_m") or DEM.recommend_profile_spacing_m())
    requested_samples = payload.get("samples")
    profile = sample_profile(
        DEM,
        tx[0],
        tx[1],
        rx[0],
        rx[1],
        samples=int(requested_samples) if requested_samples else None,
        sample_spacing_m=None if requested_samples else sample_spacing_m,
    )
    los, los_samples = check_line_of_sight(profile, tx_height_m, rx_height_m)
    fresnel_clear, fresnel_samples = check_fresnel_clearance(profile, frequency_mhz, tx_height_m, rx_height_m)
    profile_summary = summarize_profile(profile, los_samples, fresnel_samples)

    merged_samples = []
    for base, los_sample, fresnel_sample in zip(profile, los_samples, fresnel_samples):
        merged_samples.append(
            {
                "distance_m": round(base["distance_m"], 2),
                "lat": round(base["lat"], 6),
                "lon": round(base["lon"], 6),
                "elevation_m": round(base["elevation_m"], 2),
                "los_height_m": round(los_sample["los_height_m"], 2),
                "fresnel_radius_m": round(fresnel_sample["fresnel_radius_m"], 2),
                "fresnel_bottom_m": round(los_sample["los_height_m"] - (0.6 * fresnel_sample["fresnel_radius_m"]), 2),
                "los_blocked": bool(los_sample["blocked"]),
                "fresnel_blocked": bool(fresnel_sample["blocked"]),
            }
        )

    distance_m = round(profile[-1]["distance_m"], 2) if profile else 0.0
    return jsonify(
        {
            "distance_m": distance_m,
            "los": los,
            "fresnel_clearance": fresnel_clear,
            "dem_resolution_m": round(dem_resolution_m, 2),
            "sample_spacing_m": round(sample_spacing_m, 2),
            "sample_count": len(merged_samples),
            "profile_summary": profile_summary,
            "samples": merged_samples,
            "dem_warning": DEM.warning,
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
