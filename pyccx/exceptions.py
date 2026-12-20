"""Errors exposed by the SDK."""


class PyCCXError(Exception):
    pass


class ConfigurationError(PyCCXError, ValueError):
    pass


class AuthenticationError(PyCCXError):
    pass


class NetworkError(PyCCXError):
    pass


class RequestTimeoutError(NetworkError):
    pass


class ExchangeAPIError(PyCCXError):
    pass


class RateLimitError(ExchangeAPIError):
    pass


class InvalidResponseError(PyCCXError):
    pass


class UnsupportedOperationError(PyCCXError, NotImplementedError):
    pass
