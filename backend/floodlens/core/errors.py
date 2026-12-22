class FloodLensError(Exception):
    code = "internal"

    def __init__(self, message: str, hint: str | None = None):
        super().__init__(message)
        self.message = message
        self.hint = hint

    def as_dict(self) -> dict[str, str | None]:
        return {"code": self.code, "message": self.message, "hint": self.hint}


class InvalidInput(FloodLensError):
    code = "invalid_input"


class SourceUnavailable(FloodLensError):
    code = "source_unavailable"


class NoRiverFound(FloodLensError):
    code = "no_river"


class NotEnoughData(FloodLensError):
    code = "not_enough_data"
