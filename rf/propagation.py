import math


LOG_DISTANCE_EXPONENTS = {
    "abierto": 2.2,
    "rural": 2.6,
    "suburbano": 3.0,
    "urbano": 3.5,
    "vegetación": 3.8,
    "vegetacion": 3.8,
    "obstruido": 4.0,
}


def fspl_loss_db(frequency_mhz: float, distance_km: float) -> float:
    distance_km = max(distance_km, 1e-6)
    frequency_mhz = max(frequency_mhz, 1e-6)
    return 32.44 + 20.0 * math.log10(frequency_mhz) + 20.0 * math.log10(distance_km)


def log_distance_loss_db(
    distance_m: float,
    frequency_mhz: float,
    n: float,
    d0_m: float = 1.0,
    sigma_db: float = 0.0,
) -> float:
    distance_m = max(distance_m, d0_m)
    d0_m = max(d0_m, 1e-6)
    reference_loss_db = fspl_loss_db(frequency_mhz, d0_m / 1000.0)
    return reference_loss_db + 10.0 * n * math.log10(distance_m / d0_m) + sigma_db


def get_path_loss_db(
    model: str,
    frequency_mhz: float,
    distance_m: float,
    environment: str = "suburbano",
    sigma_db: float = 0.0,
    tx_height_m: float = 10.0,
    rx_height_m: float = 1.5,
    los_clear: bool = True,
    fresnel_clear: bool = True,
    terrain_loss_db: float = 0.0,
) -> float:
    model_key = (model or "fspl_terrain").lower()
    if model_key == "log_distance":
        exponent = LOG_DISTANCE_EXPONENTS.get(environment.lower(), LOG_DISTANCE_EXPONENTS["suburbano"])
        return log_distance_loss_db(distance_m, frequency_mhz, exponent, sigma_db=sigma_db)
    if model_key == "longley_rice":
        return longley_rice_loss_db(
            frequency_mhz,
            distance_m,
            environment=environment,
            tx_height_m=tx_height_m,
            rx_height_m=rx_height_m,
            los_clear=los_clear,
            fresnel_clear=fresnel_clear,
            terrain_loss_db=terrain_loss_db,
        )
    if model_key == "itu_p1812":
        return itu_r_p1812_loss_db(
            frequency_mhz,
            distance_m,
            environment=environment,
            tx_height_m=tx_height_m,
            rx_height_m=rx_height_m,
            los_clear=los_clear,
            fresnel_clear=fresnel_clear,
            terrain_loss_db=terrain_loss_db,
        )
    return fspl_loss_db(frequency_mhz, distance_m / 1000.0)


def antenna_height_correction_db(tx_height_m: float, rx_height_m: float) -> float:
    tx_correction = 3.0 * math.log10(max(tx_height_m, 1.0) / 10.0)
    rx_correction = 3.0 * math.log10(max(rx_height_m, 1.0) / 1.5)
    return tx_correction + rx_correction


def terrain_excess_loss_db(los_clear: bool, fresnel_clear: bool, terrain_loss_db: float) -> float:
    if not los_clear:
        return max(terrain_loss_db, 28.0)
    if not fresnel_clear:
        return max(terrain_loss_db, 12.0)
    return max(terrain_loss_db * 0.25, 0.0)


def longley_rice_loss_db(
    frequency_mhz: float,
    distance_m: float,
    environment: str = "suburbano",
    tx_height_m: float = 10.0,
    rx_height_m: float = 1.5,
    los_clear: bool = True,
    fresnel_clear: bool = True,
    terrain_loss_db: float = 0.0,
) -> float:
    """Terrain-aware Longley-Rice-style approximation for planning scenarios."""
    distance_km = max(distance_m / 1000.0, 0.001)
    base_loss = fspl_loss_db(frequency_mhz, distance_km)
    environment_n = LOG_DISTANCE_EXPONENTS.get(environment.lower(), LOG_DISTANCE_EXPONENTS["suburbano"])
    distance_excess = max(environment_n - 2.0, 0.0) * 6.0 * math.log10(max(distance_km, 1.0))
    return (
        base_loss
        + distance_excess
        + terrain_excess_loss_db(los_clear, fresnel_clear, terrain_loss_db)
        - antenna_height_correction_db(tx_height_m, rx_height_m)
    )


def itu_r_p1812_loss_db(
    frequency_mhz: float,
    distance_m: float,
    environment: str = "suburbano",
    tx_height_m: float = 10.0,
    rx_height_m: float = 1.5,
    los_clear: bool = True,
    fresnel_clear: bool = True,
    terrain_loss_db: float = 0.0,
) -> float:
    """ITU-R P.1812-inspired terrestrial path-loss approximation."""
    distance_km = max(distance_m / 1000.0, 0.001)
    base_loss = fspl_loss_db(frequency_mhz, distance_km)
    clutter_family_loss = {
        "abierto": 0.0,
        "rural": 2.0,
        "suburbano": 5.0,
        "urbano": 9.0,
        "vegetación": 11.0,
        "vegetacion": 11.0,
        "urbano denso": 15.0,
    }.get(environment.lower(), 5.0)
    diffraction_loss = terrain_excess_loss_db(los_clear, fresnel_clear, terrain_loss_db) * 0.85
    distance_term = 4.0 * math.log10(max(distance_km, 1.0))
    return base_loss + clutter_family_loss + diffraction_loss + distance_term - antenna_height_correction_db(tx_height_m, rx_height_m)
