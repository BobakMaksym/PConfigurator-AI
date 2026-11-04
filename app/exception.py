class BaseError(Exception):
    def __init__(self, msg: str) -> None:
        super().__init__(msg)
        self.msg = msg


class NotFoundError(BaseError):
    pass


class AccessDeniedError(BaseError):
    pass
