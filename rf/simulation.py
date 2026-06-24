from __future__ import annotations

import math
from dataclasses import dataclass, field

from pyproj import Geod
from shapely.geometry import Point, box, mapping

from rf.clutter import clutter_loss_db
from rf.fresnel import check_fresnel_clearance
from rf.link_budget import classify_coverage, received_power_dbm
from rf.los import check_line_of_sight
from rf.propagation import get_path_loss_db
from rf.terrain import get_elevation, sample_profile


WGS84_GEOD = Geod(ellps="WGS84")
COVERAGE_PROFILE_MIN_SAMPLES = 8
COVERAGE_PROFILE_MAX_SAMPLES = 32
DETAILED_PROFILE_SAMPLES = 128


@dataclass
class SimulationContext:
    dem: object
    grid_resolution_m: float
    elevation_cache: dict[tuple[float, float], float] = field(default_factory=dict)
    profile_cache: dict[tuple[float, float, float, float, int], list[dict]] = field(default_factory=dict)

    def elevation(self, lat: float, lon: float) -> float:
        key = (round(lat, 6), round(lon, 6))
        if key not in self.elevation_cache:
            self.elevation_cache[key] = get_elevation(self.dem, lat, lon)
        return self.elevation_cache[key]

    def profile(self, tx_lon: float, tx_lat: float, rx_lon: float, rx_lat: float, samples: int):
        key = (round(tx_lon, 6), round(tx_lat, 6), round(rx_lon, 6), round(rx_lat, 6), samples)
        if key not in self.profile_cache:
            self.profile_cache[key] = sample_profile(self.dem, tx_lon, tx_lat, rx_lon, rx_lat, samples=samples)
        return self.profile_cache[key]


def is_base_role(role: str) -> bool:
    return isinstance(role, str) and role.lower().startswith("base")


def estimate_grid_point_count(nodes, max_radius_km: float, grid_resolution_m: float) -> int:
    if not nodes:
        return 0

    max_radius_m = max_radius_km * 1000.0
    lons = [feature["geometry"]["coordinates"][0] for feature in nodes]
    lats = [feature["geometry"]["coordinates"][1] for feature in nodes]
    centroid_lat = sum(lats) / len(lats)
    lat_step = max(grid_resolution_m / 111_320.0, 1e-9)
    lon_step = max(
        grid_resolution_m / (111_320.0 * max(math.cos(math.radians(centroid_lat)), 0.1)),
        1e-9,
    )

    lon_margin = max_radius_m / (111_320.0 * max(math.cos(math.radians(centroid_lat)), 0.1))
    lat_margin = max_radius_m / 111_320.0
    min_lon = min(lons) - lon_margin
    max_lon = max(lons) + lon_margin
    min_lat = min(lats) - lat_margin
    max_lat = max(lats) + lat_margin

    lon_count = int(math.floor((max_lon - min_lon) / lon_step)) + 1
    lat_count = int(math.floor((max_lat - min_lat) / lat_step)) + 1
    return max(lon_count, 0) * max(lat_count, 0)


def generate_grid_around_nodes(nodes, max_radius_km: float, grid_resolution_m: float):
    if not nodes:
        return []

    max_radius_m = max_radius_km * 1000.0
    lons = [feature["geometry"]["coordinates"][0] for feature in nodes]
    lats = [feature["geometry"]["coordinates"][1] for feature in nodes]
    centroid_lon = sum(lons) / len(lons)
    centroid_lat = sum(lats) / len(lats)
    center = Point(centroid_lon, centroid_lat)

    lat_step = grid_resolution_m / 111_320.0
    lon_step = grid_resolution_m / (111_320.0 * max(math.cos(math.radians(centroid_lat)), 0.1))

    min_lon = min(lons) - (max_radius_m / (111_320.0 * max(math.cos(math.radians(centroid_lat)), 0.1)))
    max_lon = max(lons) + (max_radius_m / (111_320.0 * max(math.cos(math.radians(centroid_lat)), 0.1)))
    min_lat = min(lats) - (max_radius_m / 111_320.0)
    max_lat = max(lats) + (max_radius_m / 111_320.0)

    points = []
    lat = min_lat
    while lat <= max_lat:
        lon = min_lon
        while lon <= max_lon:
            candidate = Point(lon, lat)
            inside = False
            for feature in nodes:
                node_lon, node_lat = feature["geometry"]["coordinates"]
                _, _, distance_m = WGS84_GEOD.inv(node_lon, node_lat, lon, lat)
                if distance_m <= max_radius_m:
                    inside = True
                    break
            if inside:
                points.append(candidate)
            lon += lon_step
        lat += lat_step

    if not points:
        return [center]
    return points


def infer_terrain_loss(los_clear: bool, fresnel_clear: bool) -> float:
    if not los_clear:
        return 25.0
    if not fresnel_clear:
        return 10.0
    return 0.0


def build_grid_cell_polygon(point: Point, cell_size_m: float):
    half_size_m = max(cell_size_m, 1.0) / 2.0
    lon, lat = point.x, point.y
    east_lon, _, _ = WGS84_GEOD.fwd(lon, lat, 90, half_size_m)
    west_lon, _, _ = WGS84_GEOD.fwd(lon, lat, 270, half_size_m)
    _, north_lat, _ = WGS84_GEOD.fwd(lon, lat, 0, half_size_m)
    _, south_lat, _ = WGS84_GEOD.fwd(lon, lat, 180, half_size_m)
    return box(west_lon, south_lat, east_lon, north_lat)


def coverage_profile_sample_count(distance_m: float, grid_resolution_m: float, dem) -> int:
    native_resolution_m = dem.get_native_resolution_m() if hasattr(dem, "get_native_resolution_m") else 30.0
    spacing_m = max(grid_resolution_m * 0.75, native_resolution_m * 4.0, 120.0)
    sample_count = int(math.ceil(max(distance_m, spacing_m) / spacing_m)) + 1
    return max(COVERAGE_PROFILE_MIN_SAMPLES, min(sample_count, COVERAGE_PROFILE_MAX_SAMPLES))


def evaluate_profile_clearance(profile, frequency_mhz: float, tx_height_m: float, rx_height_m: float):
    if not profile:
        return True, True, 0

    total_distance = profile[-1]["distance_m"]
    tx_total = profile[0]["elevation_m"] + tx_height_m
    rx_total = profile[-1]["elevation_m"] + rx_height_m
    los_clear = True
    fresnel_clear = True
    fresnel_blocked_samples = 0

    for point in profile:
        distance_m = point["distance_m"]
        if total_distance <= 0:
            los_height_m = tx_total
        else:
            los_height_m = tx_total + (rx_total - tx_total) * (distance_m / total_distance)

        los_blocked = point["elevation_m"] > los_height_m
        los_clear = los_clear and not los_blocked

        d1_m = distance_m
        d2_m = max(total_distance - distance_m, 0.0)
        fresnel_radius = 0.0
        if d1_m > 0.0 and d2_m > 0.0:
            wavelength_m = 299_792_458.0 / (frequency_mhz * 1_000_000.0)
            fresnel_radius = math.sqrt((wavelength_m * d1_m * d2_m) / (d1_m + d2_m))
        fresnel_blocked = point["elevation_m"] > (los_height_m - (0.6 * fresnel_radius))
        fresnel_clear = fresnel_clear and not fresnel_blocked
        if fresnel_blocked:
            fresnel_blocked_samples += 1

    return los_clear, fresnel_clear, fresnel_blocked_samples


def calculate_best_server_for_point(
    point,
    nodes,
    dem,
    params,
    context: SimulationContext | None = None,
    detailed: bool = False,
    use_terrain_profile: bool = True,
):
    best = None
    frequency_mhz = float(params["frequency_mhz"])
    rx_height_m = float(params["rx_height_m"])
    sensitivity_dbm = float(params["sensitivity_dbm"])
    fade_margin_db = float(params["fade_margin_db"])
    model = params["model"]

    for feature in nodes:
        props = feature.get("properties", {})
        tx_lon, tx_lat = feature["geometry"]["coordinates"]
        rx_lon, rx_lat = point.x, point.y
        _, _, distance_m = WGS84_GEOD.inv(tx_lon, tx_lat, rx_lon, rx_lat)
        if distance_m <= 0:
            distance_m = 1.0

        tx_height_m = float(props.get("antenna_height_m", params["tx_height_m"]))
        environment = props.get("environment", params["environment"])
        if not use_terrain_profile:
            los_clear = True
            fresnel_clear = True
            displayed_los = None
            displayed_fresnel = None
            fresnel_blocked_samples = 0
        elif detailed:
            profile = sample_profile(dem, tx_lon, tx_lat, rx_lon, rx_lat, samples=DETAILED_PROFILE_SAMPLES)
            los_clear, _ = check_line_of_sight(profile, tx_height_m, rx_height_m)
            fresnel_clear, fresnel_samples = check_fresnel_clearance(profile, frequency_mhz, tx_height_m, rx_height_m)
            displayed_los = los_clear
            displayed_fresnel = fresnel_clear
            fresnel_blocked_samples = sum(1 for sample in fresnel_samples if sample["blocked"])
        else:
            sample_count = coverage_profile_sample_count(distance_m, float(params["grid_resolution_m"]), dem)
            profile = context.profile(tx_lon, tx_lat, rx_lon, rx_lat, sample_count) if context else sample_profile(
                dem,
                tx_lon,
                tx_lat,
                rx_lon,
                rx_lat,
                samples=sample_count,
            )
            los_clear, fresnel_clear, fresnel_blocked_samples = evaluate_profile_clearance(
                profile,
                frequency_mhz,
                tx_height_m,
                rx_height_m,
            )
            displayed_los = los_clear
            displayed_fresnel = fresnel_clear
        terrain_loss_db = infer_terrain_loss(los_clear, fresnel_clear)
        path_loss_db = get_path_loss_db(
            model,
            frequency_mhz,
            distance_m,
            environment,
            tx_height_m=tx_height_m,
            rx_height_m=rx_height_m,
            los_clear=los_clear,
            fresnel_clear=fresnel_clear,
            terrain_loss_db=terrain_loss_db,
        )
        terrain_loss_for_budget_db = 0.0 if str(model).lower() in ("longley_rice", "itu_p1812") else terrain_loss_db
        env_loss_db = clutter_loss_db(environment)
        pr_dbm = received_power_dbm(
            tx_power_dbm=float(props.get("tx_power_dbm", params["tx_power_dbm"])),
            tx_gain_dbi=float(props.get("tx_gain_dbi", params["tx_gain_dbi"])),
            rx_gain_dbi=float(props.get("rx_gain_dbi", params["rx_gain_dbi"])),
            path_loss_db=path_loss_db,
            cable_loss_db=float(props.get("cable_loss_db", params["cable_loss_db"])),
            clutter_loss_db_value=env_loss_db,
            terrain_loss_db=terrain_loss_for_budget_db,
            fade_margin_db=fade_margin_db,
        )
        record = {
            "node_name": props.get("name", "Nodo sin nombre"),
            "pr_dbm": round(pr_dbm, 2),
            "link_margin_db": round(pr_dbm - sensitivity_dbm, 2),
            "coverage_class": classify_coverage(pr_dbm, sensitivity_dbm),
            "distance_m": round(distance_m, 1),
            "los": displayed_los,
            "fresnel_clearance": displayed_fresnel,
            "terrain_loss_db": terrain_loss_db,
            "clutter_loss_db": env_loss_db,
            "path_loss_db": round(path_loss_db, 2),
            "receiver_elevation_m": round(context.elevation(rx_lat, rx_lon) if context else get_elevation(dem, rx_lat, rx_lon), 2),
            "tx_height_m": tx_height_m,
            "rx_height_m": rx_height_m,
            "environment": environment,
            "fresnel_blocked_samples": fresnel_blocked_samples,
        }
        if best is None or record["pr_dbm"] > best["pr_dbm"]:
            best = record

    return best


def analyze_point_to_point_link(tx_feature, rx_feature, dem, params):
    tx_props = tx_feature.get("properties", {})
    rx_props = rx_feature.get("properties", {})
    tx_lon, tx_lat = tx_feature["geometry"]["coordinates"]
    rx_lon, rx_lat = rx_feature["geometry"]["coordinates"]
    _, _, distance_m = WGS84_GEOD.inv(tx_lon, tx_lat, rx_lon, rx_lat)
    frequency_mhz = float(params["frequency_mhz"])
    fade_margin_db = float(params["fade_margin_db"])
    tx_height_m = float(tx_props.get("antenna_height_m", params["tx_height_m"]))
    rx_height_m = float(rx_props.get("antenna_height_m", params["rx_height_m"]))
    environment = tx_props.get("environment", params["environment"])
    profile = sample_profile(dem, tx_lon, tx_lat, rx_lon, rx_lat, samples=DETAILED_PROFILE_SAMPLES)
    los_clear, _ = check_line_of_sight(profile, tx_height_m, rx_height_m)
    fresnel_clear, _ = check_fresnel_clearance(profile, frequency_mhz, tx_height_m, rx_height_m)
    terrain_loss_db = infer_terrain_loss(los_clear, fresnel_clear)
    path_loss_db = get_path_loss_db(
        params["model"],
        frequency_mhz,
        distance_m,
        environment,
        tx_height_m=tx_height_m,
        rx_height_m=rx_height_m,
        los_clear=los_clear,
        fresnel_clear=fresnel_clear,
        terrain_loss_db=terrain_loss_db,
    )
    terrain_loss_for_budget_db = 0.0 if str(params["model"]).lower() in ("longley_rice", "itu_p1812") else terrain_loss_db
    env_loss_db = clutter_loss_db(environment)
    pr_dbm = received_power_dbm(
        tx_power_dbm=float(tx_props.get("tx_power_dbm", params["tx_power_dbm"])),
        tx_gain_dbi=float(tx_props.get("tx_gain_dbi", params["tx_gain_dbi"])),
        rx_gain_dbi=float(rx_props.get("rx_gain_dbi", params["rx_gain_dbi"])),
        path_loss_db=path_loss_db,
        cable_loss_db=float(tx_props.get("cable_loss_db", params["cable_loss_db"])),
        clutter_loss_db_value=env_loss_db,
        terrain_loss_db=terrain_loss_for_budget_db,
        fade_margin_db=fade_margin_db,
    )
    coverage_class = classify_coverage(pr_dbm, float(params["sensitivity_dbm"]))
    status = "operativo" if pr_dbm >= float(params["sensitivity_dbm"]) and los_clear else "degradado"
    if pr_dbm < float(params["sensitivity_dbm"]):
        status = "sin cobertura"
    tx_role = tx_props.get("role", "")
    rx_role = rx_props.get("role", "")
    if is_base_role(tx_role) and is_base_role(rx_role):
        link_type = "backbone"
    elif "abonado" in str(tx_role).lower() or "abonado" in str(rx_role).lower():
        link_type = "acceso"
    else:
        link_type = "mixto"
    return {
        "type": "Feature",
        "properties": {
            "link_name": f"{tx_props.get('name', 'TX')} -> {rx_props.get('name', 'RX')}",
            "tx_name": tx_props.get("name", "TX"),
            "rx_name": rx_props.get("name", "RX"),
            "tx_role": tx_role,
            "rx_role": rx_role,
            "link_type": link_type,
            "distance_m": round(distance_m, 1),
            "pr_dbm": round(pr_dbm, 2),
            "link_margin_db": round(pr_dbm - float(params["sensitivity_dbm"]), 2),
            "path_loss_db": round(path_loss_db, 2),
            "terrain_loss_db": terrain_loss_db,
            "clutter_loss_db": env_loss_db,
            "los": los_clear,
            "fresnel_clearance": fresnel_clear,
            "coverage_class": coverage_class,
            "status": status,
        },
        "geometry": {
            "type": "LineString",
            "coordinates": [[tx_lon, tx_lat], [rx_lon, rx_lat]],
        },
    }


def analyze_node_links(nodes, dem, params):
    features = []
    for index, tx_feature in enumerate(nodes):
        for rx_feature in nodes[index + 1 :]:
            features.append(analyze_point_to_point_link(tx_feature, rx_feature, dem, params))
    return {"type": "FeatureCollection", "features": features}


def analyze_nodes_against_network(nodes, dem, params):
    features = []
    base_nodes = [feature for feature in nodes if is_base_role(feature.get("properties", {}).get("role", ""))]
    context = SimulationContext(dem=dem, grid_resolution_m=float(params["grid_resolution_m"]))

    for feature in nodes:
        props = feature.get("properties", {})
        node_name = props.get("name", "Nodo sin nombre")
        role = props.get("role", "")
        lon, lat = feature["geometry"]["coordinates"]

        if is_base_role(role):
            assessment = {
                "type": "Feature",
                "properties": {
                    "node_name": node_name,
                    "role": role,
                    "status": "emisor",
                    "best_node": node_name,
                    "pr_dbm": None,
                    "link_margin_db": None,
                    "coverage_class": "base",
                    "distance_m": 0.0,
                    "los": True,
                    "fresnel_clearance": True,
                    "terrain_loss_db": 0.0,
                    "path_loss_db": 0.0,
                    "receiver_elevation_m": round(context.elevation(lat, lon), 2),
                },
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
            }
            features.append(assessment)
            continue

        candidate_bases = [base for base in base_nodes if base is not feature]
        if not candidate_bases:
            assessment = {
                "type": "Feature",
                "properties": {
                    "node_name": node_name,
                    "role": role,
                    "status": "sin base disponible",
                    "best_node": None,
                    "pr_dbm": None,
                    "link_margin_db": None,
                    "coverage_class": "sin base",
                    "distance_m": None,
                    "los": None,
                    "fresnel_clearance": None,
                    "terrain_loss_db": None,
                    "path_loss_db": None,
                    "receiver_elevation_m": round(context.elevation(lat, lon), 2),
                },
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
            }
            features.append(assessment)
            continue

        best = calculate_best_server_for_point(Point(lon, lat), candidate_bases, dem, params, context=context, detailed=True)
        status = "conectado" if best and best["coverage_class"] != "fuera" else "sin cobertura"
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "node_name": node_name,
                    "role": role,
                    "status": status,
                    "best_node": best["node_name"] if best else None,
                    "pr_dbm": best["pr_dbm"] if best else None,
                    "link_margin_db": best["link_margin_db"] if best else None,
                    "coverage_class": best["coverage_class"] if best else "sin cobertura",
                    "distance_m": best["distance_m"] if best else None,
                    "los": best["los"] if best else None,
                    "fresnel_clearance": best["fresnel_clearance"] if best else None,
                    "terrain_loss_db": best["terrain_loss_db"] if best else None,
                    "path_loss_db": best["path_loss_db"] if best else None,
                    "receiver_elevation_m": round(context.elevation(lat, lon), 2),
                },
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
            }
        )

    return {"type": "FeatureCollection", "features": features}


def simulate_coverage(nodes, dem, params):
    grid_resolution_m = float(params["grid_resolution_m"])
    context = SimulationContext(dem=dem, grid_resolution_m=grid_resolution_m)
    transmitter_nodes = [
        feature for feature in nodes if is_base_role(feature.get("properties", {}).get("role", ""))
    ] or nodes
    grid = generate_grid_around_nodes(
        transmitter_nodes,
        max_radius_km=float(params["max_radius_km"]),
        grid_resolution_m=grid_resolution_m,
    )
    features = []
    for point in grid:
        best = calculate_best_server_for_point(
            point,
            transmitter_nodes,
            dem,
            params,
            context=context,
            use_terrain_profile=False,
        )
        if best is None:
            continue
        cell_polygon = build_grid_cell_polygon(point, grid_resolution_m)
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "center_lon": round(point.x, 6),
                    "center_lat": round(point.y, 6),
                    "pr_dbm": best["pr_dbm"],
                    "link_margin_db": best["link_margin_db"],
                    "coverage_class": best["coverage_class"],
                    "best_node": best["node_name"],
                    "los": best["los"],
                    "fresnel_clearance": best["fresnel_clearance"],
                    "terrain_loss_db": best["terrain_loss_db"],
                    "clutter_loss_db": best["clutter_loss_db"],
                    "path_loss_db": best["path_loss_db"],
                    "distance_m": best["distance_m"],
                    "receiver_elevation_m": best["receiver_elevation_m"],
                    "environment": best["environment"],
                    "grid_resolution_m": grid_resolution_m,
                },
                "geometry": mapping(cell_polygon),
            }
        )
    return {"type": "FeatureCollection", "features": features}
