class SlotTakenError(Exception):
    def __init__(self, slot_start_utc: str):
        self.slot_start_utc = slot_start_utc
