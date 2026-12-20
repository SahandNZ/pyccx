from abc import abstractmethod
from math import isfinite
from typing import Dict, Tuple
from urllib import parse

import requests
from requests import Response
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from pyccx.exceptions import (
    AuthenticationError,
    ConfigurationError,
    InvalidResponseError,
    NetworkError,
    RateLimitError,
    RequestTimeoutError,
)
from pyccx.interface.client import Client


class HttpsClient(Client):
    def __init__(
        self, base_url: str, key: str, secret_key: str, proxies: Dict[str, str], timeout=(5, 30)
    ):
        super().__init__(base_url, key, secret_key, proxies)
        if (
            not isinstance(timeout, (tuple, list))
            or len(timeout) != 2
            or any(
                not isinstance(value, (int, float)) or not isfinite(value) or value <= 0
                for value in timeout
            )
        ):
            raise ConfigurationError("Timeout must contain positive finite connect and read values")
        self.timeout = tuple(timeout)
        self.session = requests.Session()
        # Only unsigned public GET calls are retried, below.
        self.session.mount("https://", HTTPAdapter(max_retries=Retry(total=0)))

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    @abstractmethod
    def sign(self, method: str, endpoint: str, params: Dict, timestamp: int) -> str:
        raise NotImplementedError()

    @abstractmethod
    def prepare(
        self, method: str, endpoint: str, params: Dict, sign: bool
    ) -> Tuple[Dict, Dict, Dict]:
        raise NotImplementedError()

    @abstractmethod
    def parse(self, response: Response):
        raise NotImplementedError()

    def __request(self, method: str, endpoint: str, params: Dict, sign: bool):
        if not endpoint.startswith("/") or endpoint.startswith("//"):
            raise ConfigurationError("Endpoint must be an absolute path")
        if sign and not (self._key and self._secret_key):
            raise AuthenticationError("API key and secret are required")
        url = parse.urljoin(self._base_url, endpoint)
        headers, params, body = self.prepare(method, endpoint, params, sign)
        attempts = 3 if method == "GET" and not sign else 1
        for attempt in range(attempts):
            try:
                response = self.session.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    proxies=self._proxies,
                    timeout=self.timeout,
                    allow_redirects=False,
                    **body,
                )
            except requests.Timeout:
                if attempt + 1 == attempts:
                    raise RequestTimeoutError("Request timed out") from None
            except requests.RequestException:
                if attempt + 1 == attempts:
                    raise NetworkError("Request failed") from None
            else:
                if response.status_code == 429:
                    raise RateLimitError("Exchange rate limit exceeded")
                if response.status_code not in (502, 503, 504) or attempt + 1 == attempts:
                    try:
                        return self.parse(response)
                    except ValueError:
                        raise InvalidResponseError("Invalid exchange response") from None
            import time

            time.sleep(0.25 * 2**attempt)

    def get(self, endpoint: str, params: Dict = None, sign: bool = False):
        return self.__request(method="GET", endpoint=endpoint, params=params, sign=sign)

    def post(self, endpoint: str, params: Dict = None, sign: bool = False):
        return self.__request(method="POST", endpoint=endpoint, params=params, sign=sign)

    def delete(self, endpoint: str, params: Dict = None, sign: bool = False):
        return self.__request(method="DELETE", endpoint=endpoint, params=params, sign=sign)
