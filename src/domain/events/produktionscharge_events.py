from datetime import datetime


class ProduktionschargeFreigegeben:
    """Domain event for production batch release"""

    def __init__(
        self,
        aggregate_id: str,
        charge_number: str,
        released_by: str,
        released_at: datetime,
    ):
        self.event_type = "ProduktionschargeFreigegeben"
        self.aggregate_id = aggregate_id
        self.charge_number = charge_number
        self.released_by = released_by
        self.released_at = released_at
        self.timestamp = released_at
