def check_line_of_sight(profile, tx_height_m: float, rx_height_m: float):
    if not profile:
        return True, []

    total_distance = profile[-1]["distance_m"]
    tx_total = profile[0]["elevation_m"] + tx_height_m
    rx_total = profile[-1]["elevation_m"] + rx_height_m
    evaluated = []
    los = True

    for point in profile:
        distance_m = point["distance_m"]
        if total_distance <= 0:
            expected_height = tx_total
        else:
            expected_height = tx_total + (rx_total - tx_total) * (distance_m / total_distance)
        blocked = point["elevation_m"] > expected_height
        los = los and not blocked
        evaluated.append(
            {
                "distance_m": distance_m,
                "elevation_m": point["elevation_m"],
                "los_height_m": expected_height,
                "blocked": blocked,
            }
        )

    return los, evaluated

