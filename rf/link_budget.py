def received_power_dbm(
    tx_power_dbm: float,
    tx_gain_dbi: float,
    rx_gain_dbi: float,
    path_loss_db: float,
    cable_loss_db: float = 1.0,
    clutter_loss_db_value: float = 0.0,
    terrain_loss_db: float = 0.0,
    fade_margin_db: float = 10.0,
) -> float:
    return (
        tx_power_dbm
        + tx_gain_dbi
        + rx_gain_dbi
        - path_loss_db
        - cable_loss_db
        - clutter_loss_db_value
        - terrain_loss_db
        - fade_margin_db
    )


def classify_coverage(pr_dbm: float, sensitivity_dbm: float = -139.0) -> str:
    if pr_dbm >= -60.0:
        return "excelente"
    if pr_dbm >= -90.0:
        return "buena"
    if pr_dbm >= -120.0:
        return "débil"
    return "fuera"
