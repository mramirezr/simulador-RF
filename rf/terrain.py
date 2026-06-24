from __future__ import annotations

from pathlib import Path

import numpy as np
from pyproj import Geod, Transformer

try:
    import rasterio
except ImportError:  # pragma: no cover
    rasterio = None


WGS84_GEOD = Geod(ellps="WGS84")


class DEMData:
    def __init__(self, dataset=None, path: Path | None = None, warning: str | None = None):
        self.dataset = dataset
        self.path = path
        self.warning = warning
        self.available = dataset is not None
        if dataset is not None:
            self.transformer_to_dem = Transformer.from_crs("EPSG:4326", dataset.crs, always_xy=True)
            self.transformer_to_wgs84 = Transformer.from_crs(dataset.crs, "EPSG:4326", always_xy=True)
            self.bounds = dataset.bounds
            self.resolution_m = self._estimate_resolution_m()
        else:
            self.transformer_to_dem = None
            self.transformer_to_wgs84 = None
            self.bounds = None
            self.resolution_m = 30.0

    def _estimate_resolution_m(self) -> float:
        if not self.available:
            return 30.0
        try:
            if self.dataset.crs and self.dataset.crs.is_geographic:
                bounds = self.dataset.bounds
                center_lat = (bounds.top + bounds.bottom) / 2.0
                center_lon = (bounds.left + bounds.right) / 2.0
                lon_step = (bounds.right - bounds.left) / max(self.dataset.width, 1)
                lat_step = (bounds.top - bounds.bottom) / max(self.dataset.height, 1)
                _, _, res_x = WGS84_GEOD.inv(center_lon, center_lat, center_lon + lon_step, center_lat)
                _, _, res_y = WGS84_GEOD.inv(center_lon, center_lat, center_lon, center_lat + lat_step)
                resolution = (abs(res_x) + abs(res_y)) / 2.0
                return max(resolution, 1.0)

            res_x = abs(float(self.dataset.transform.a))
            res_y = abs(float(self.dataset.transform.e))
            resolution = (res_x + res_y) / 2.0
            return max(resolution, 1.0)
        except Exception:
            return 30.0

    def get_native_resolution_m(self) -> float:
        return max(float(self.resolution_m or 30.0), 1.0)

    def recommend_profile_spacing_m(self) -> float:
        # Mantiene el perfil cerca de la resolución nativa del DEM sin sobremuestrear de más.
        native_resolution_m = self.get_native_resolution_m()
        return max(min(native_resolution_m, 30.0), 5.0)

    def recommend_profile_samples(self, distance_m: float) -> int:
        spacing_m = self.recommend_profile_spacing_m()
        sample_count = int(np.ceil(max(distance_m, spacing_m) / spacing_m)) + 1
        return max(sample_count, 2)

    def get_elevation(self, lat: float, lon: float) -> float:
        if not self.available:
            return 0.0
        try:
            x, y = self.transformer_to_dem.transform(lon, lat)
            row_float, col_float = self.dataset.index(x, y, op=float)
            if (
                row_float < 0
                or col_float < 0
                or row_float >= self.dataset.height - 1
                or col_float >= self.dataset.width - 1
            ):
                return 0.0

            row0 = int(np.floor(row_float))
            col0 = int(np.floor(col_float))
            row1 = min(row0 + 1, self.dataset.height - 1)
            col1 = min(col0 + 1, self.dataset.width - 1)
            window = ((row0, row1 + 1), (col0, col1 + 1))
            values = self.dataset.read(1, window=window, boundless=True, fill_value=0)
            if values.size == 0:
                return 0.0

            dy = row_float - row0
            dx = col_float - col0
            q11 = float(values[0, 0])
            q21 = float(values[0, min(1, values.shape[1] - 1)])
            q12 = float(values[min(1, values.shape[0] - 1), 0])
            q22 = float(values[min(1, values.shape[0] - 1), min(1, values.shape[1] - 1)])

            top = q11 * (1.0 - dx) + q21 * dx
            bottom = q12 * (1.0 - dx) + q22 * dx
            return float(top * (1.0 - dy) + bottom * dy)
        except Exception:
            return 0.0

    def sample_profile(
        self,
        tx_lon: float,
        tx_lat: float,
        rx_lon: float,
        rx_lat: float,
        samples: int | None = None,
        sample_spacing_m: float | None = None,
    ):
        _, _, distance_m = WGS84_GEOD.inv(tx_lon, tx_lat, rx_lon, rx_lat)
        if sample_spacing_m is not None:
            samples = int(np.ceil(max(distance_m, sample_spacing_m) / max(sample_spacing_m, 1.0))) + 1
        if samples is None:
            samples = self.recommend_profile_samples(distance_m)
        samples = max(samples, 2)
        intermediate = WGS84_GEOD.npts(tx_lon, tx_lat, rx_lon, rx_lat, samples - 2)
        coords = [(tx_lon, tx_lat), *intermediate, (rx_lon, rx_lat)]
        profile = []

        for lon, lat in coords:
            if profile:
                prev = profile[-1]
                _, _, segment_distance = WGS84_GEOD.inv(prev["lon"], prev["lat"], lon, lat)
                total_distance = prev["distance_m"] + segment_distance
            else:
                total_distance = 0.0
            profile.append(
                {
                    "lon": lon,
                    "lat": lat,
                    "distance_m": total_distance,
                    "elevation_m": self.get_elevation(lat, lon),
                }
            )
        return profile


def discover_dem_path(path: Path) -> Path | None:
    if path.exists():
        return path
    if path.parent.exists():
        tif_files = sorted(path.parent.glob("*.tif"))
        if tif_files:
            return tif_files[0]
    return None


def load_dem(path: Path | str) -> DEMData:
    path = Path(path)
    dem_path = discover_dem_path(path)
    if rasterio is None:
        return DEMData(path=dem_path or path, warning="rasterio no está instalado; se usará elevación 0.")
    if dem_path is None:
        return DEMData(path=path, warning=f"No se encontró el DEM en {path.parent}. Se usará elevación 0.")
    try:
        dataset = rasterio.open(dem_path)
        warning = None
        if dem_path.name != path.name:
            warning = f"Se cargó DEM alternativo: {dem_path.name}"
        return DEMData(dataset=dataset, path=dem_path, warning=warning)
    except Exception as exc:
        return DEMData(path=dem_path, warning=f"No fue posible abrir el DEM ({exc}); se usará elevación 0.")


def get_elevation(dem: DEMData, lat: float, lon: float) -> float:
    return dem.get_elevation(lat, lon)


def sample_profile(
    dem: DEMData,
    tx_lon: float,
    tx_lat: float,
    rx_lon: float,
    rx_lat: float,
    samples: int | None = None,
    sample_spacing_m: float | None = None,
):
    return dem.sample_profile(
        tx_lon,
        tx_lat,
        rx_lon,
        rx_lat,
        samples=samples,
        sample_spacing_m=sample_spacing_m,
    )
