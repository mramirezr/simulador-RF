from __future__ import annotations

import math


SPREADING_FACTOR_SNR_LIMIT_DB = {
    6: -5.0,
    7: -7.5,
    8: -10.0,
    9: -12.5,
    10: -15.0,
    11: -17.5,
    12: -20.0,
}


def lora_noise_floor_dbm(bandwidth_khz: float, noise_figure_db: float = 6.0) -> float:
    bandwidth_hz = max(float(bandwidth_khz) * 1000.0, 1.0)
    return -174.0 + 10.0 * math.log10(bandwidth_hz) + noise_figure_db


def lora_sensitivity_dbm(spreading_factor: int, bandwidth_khz: float, noise_figure_db: float = 6.0) -> float:
    snr_limit_db = SPREADING_FACTOR_SNR_LIMIT_DB.get(int(spreading_factor), SPREADING_FACTOR_SNR_LIMIT_DB[12])
    return round(lora_noise_floor_dbm(bandwidth_khz, noise_figure_db) + snr_limit_db, 1)
