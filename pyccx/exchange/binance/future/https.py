import hashlib
import hmac
import json
from datetime import datetime
from typing import Dict, Tuple
from urllib import parse

from requests import Response

from pyccx.exchange.binance.future.exception import BinanceFutureHttpsException
from pyccx.interface.https import HttpsClient


class BinanceFutureHttpsClient(HttpsClient):
    def __init__(
        self,
        key: str = None,
        secret_key: str = None,
        proxies: Dict[str, str] = None,
        timeout=(5, 30),
    ):
        super().__init__(
            base_url="https://fapi.binance.com",
            key=key,
            secret_key=secret_key,
            proxies=proxies,
            timeout=timeout,
        )

    def sign(self, method: str, endpoint: str, params: Dict, request_time: int) -> str:
        to_sign = parse.urlencode(params)
        return hmac.new(
            self._secret_key.encode(), msg=to_sign.encode(), digestmod=hashlib.sha256
        ).hexdigest()

    def prepare(
        self, method: str, endpoint: str, params: Dict, sign: bool
    ) -> Tuple[Dict, Dict, Dict]:
        request_time = int(datetime.now().timestamp() * 1000)
        headers = {}
        params = {key: value for key, value in (params or {}).items() if value is not None}
        if sign:
            headers["X-MBX-APIKEY"] = self._key
            params.pop("signature", None)
            params["timestamp"] = request_time
            params["signature"] = self.sign(
                method=method, endpoint=endpoint, params=params, request_time=request_time
            )

        return headers, params, {}

    def parse(self, response: Response):
        if not 200 <= response.status_code < 300:
            raise BinanceFutureHttpsException(f"HTTP {response.status_code}")
        return json.loads(response.text)
