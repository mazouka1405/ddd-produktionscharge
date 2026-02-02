from enum import Enum


class ChargeStatus(Enum):
    """Production batch status values"""

    ERSTELLT = "erstellt"
    FREIGEGEBEN = "freigegeben"
    GEPRÜFT = "geprüft"
    GESPERRT = "gesperrt"
    ABGESCHLOSSEN = "abgeschlossen"
