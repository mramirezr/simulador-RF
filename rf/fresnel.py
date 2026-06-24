import math


SPEED_OF_LIGHT_M_S = 299_792_458.0


def fresnel_radius_m(frequency_mhz: float, d1_m: float, d2_m: float) -> float:
    if d1_m <= 0.0 or d2_m <= 0.0:
        return 0.0
    wavelength_m = SPEED_OF_LIGHT_M_S / (frequency_mhz * 1_000_000.0)
    return math.sqrt((wavelength_m * d1_m * d2_m) / (d1_m + d2_m))


def check_fresnel_clearance(
    profile,
    frequency_mhz: float,
    tx_height_m: float,
    rx_height_m: float,
    clearance_ratio: float = 0.6,
):
    if not profile:
        return True, []

    total_distance = profile[-1]["distance_m"]
    tx_total = profile[0]["elevation_m"] + tx_height_m
    rx_total = profile[-1]["elevation_m"] + rx_height_m
    samples = []
    obstructed = False

    for point in profile:
        distance_m = point["distance_m"]
        if total_distance <= 0:
            los_height_m = tx_total
        else:
            los_height_m = tx_total + (rx_total - tx_total) * (distance_m / total_distance)
        d1_m = distance_m
        d2_m = max(total_distance - distance_m, 0.0)
        fresnel_radius = fresnel_radius_m(frequency_mhz, d1_m, d2_m)
        allowed_clearance = los_height_m - (clearance_ratio * fresnel_radius)
        blocked = point["elevation_m"] > allowed_clearance
        obstructed = obstructed or blocked
        samples.append(
            {
                "distance_m": distance_m,
                "elevation_m": point["elevation_m"],
                "los_height_m": los_height_m,
                "fresnel_radius_m": fresnel_radius,
                "blocked": blocked,
            }
        )

    return not obstructed, samples

