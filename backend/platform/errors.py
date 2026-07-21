class DomainError(Exception):
    """Base error converted to a safe API response by the gateway."""


class NotFoundError(DomainError):
    pass


class ValidationError(DomainError):
    pass


class InsufficientSampleError(DomainError):
    pass
