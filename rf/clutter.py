CLUTTER_LOSSES_DB = {
    "abierto": 0.0,
    "rural": 3.0,
    "suburbano": 10.0,
    "urbano": 18.0,
    "vegetación": 15.0,
    "vegetacion": 15.0,
    "urbano denso": 25.0,
    "obstruido": 20.0,
}


def clutter_loss_db(environment: str) -> float:
    if not environment:
        return CLUTTER_LOSSES_DB["suburbano"]
    return CLUTTER_LOSSES_DB.get(environment.strip().lower(), CLUTTER_LOSSES_DB["suburbano"])

