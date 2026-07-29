import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DEM_DIR = DATA_DIR / "dem"
DEM_UPLOAD_DIR = Path(os.environ.get("DEM_UPLOAD_DIR", DEM_DIR))
NODES_DIR = DATA_DIR / "nodes"
STATIC_DIR = BASE_DIR / "static"
OUTPUT_DIR = STATIC_DIR / "output"

EXPECTED_DEM_NAME = "15_México_r15m_v4.tif"
DEFAULT_DEM_PATH = Path(os.environ.get("DEM_PATH", DEM_UPLOAD_DIR / EXPECTED_DEM_NAME))
DEFAULT_NODES_PATH = NODES_DIR / "nodes_example.geojson"
WORKING_NODES_PATH = NODES_DIR / "nodes_working.geojson"
DEFAULT_COVERAGE_PATH = OUTPUT_DIR / "coverage.geojson"

DEFAULT_SIMULATION_PARAMS = {
    "frequency_mhz": 915.0,
    "sensitivity_dbm": -139.0,
    "spreading_factor": 12,
    "bandwidth_khz": 125.0,
    "coding_rate": "4/5",
    "noise_figure_db": 6.0,
    "rx_height_m": 1.5,
    "model": "fspl_terrain",
    "grid_resolution_m": 500.0,
    "grid_radius_cells": 20.0,
    "max_radius_km": 10.0,
    "fade_margin_db": 10.0,
    "tx_height_m": 10.0,
    "tx_power_dbm": 20.0,
    "tx_gain_dbi": 8.0,
    "rx_gain_dbi": 2.0,
    "cable_loss_db": 1.0,
    "environment": "suburbano",
}
