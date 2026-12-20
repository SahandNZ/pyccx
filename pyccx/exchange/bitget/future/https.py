import base64
import hashlib
import hmac
import json
from datetime import datetime
from typing import Dict, Tuple
from urllib import parse

from requests import Response

from pyccx.exchange.bitget.future.exception import BitgetFutureHttpsException
from pyccx.interface.https import HttpsClient


class BitgetFutureHttpsClient(HttpsClient):
    def __init__(
        self,
        key: str = None,
        secret_key: str = None,
        passphrase: str = None,
        proxies=None,
        timeout=(5, 30),
    ):
        super().__init__(
            base_url="https://api.bitget.com",
            key=key,
            secret_key=secret_key,
            proxies=proxies,
            timeout=timeout,
        )
        self._passphrase: str = passphrase

    def sign(self, method: str, endpoint: str, params: Dict, request_time: int) -> str:
        params_str = (
            "?" + parse.urlencode(list(params.items())) if "GET" == method and params else ""
        )
        body_str = json.dumps(params) if "POST" == method else ""
        to_sign = str(request_time) + method.upper() + endpoint + params_str + body_str
        payload = hmac.new(
            self._secret_key.encode("utf-8"), to_sign.encode("utf-8"), hashlib.sha256
        ).digest()
        return base64.b64encode(payload).decode("utf-8")

    def prepare(
        self, method: str, endpoint: str, params: Dict, sign: bool
    ) -> Tuple[Dict, Dict, Dict]:
        request_time = int(datetime.now().timestamp() * 1000)
        headers = {
            "Content-Type": "application/json",
        }
        if sign:
            from pyccx.exceptions import AuthenticationError

            if not self._passphrase:
                raise AuthenticationError("Passphrase required")
            headers.update(
                {
                    "ACCESS-KEY": self._key,
                    "ACCESS-TIMESTAMP": str(request_time),
                    "ACCESS-PASSPHRASE": self._passphrase,
                }
            )
            headers["ACCESS-SIGN"] = self.sign(method, endpoint, params, request_time)

        body = json.dumps(params) if "POST" == method else ""
        params = params if "GET" == method and params is not None else {}

        return headers, params, {"data": body}

    def parse(self, response: Response):
        if not 200 <= response.status_code < 300:
            raise BitgetFutureHttpsException(f"HTTP {response.status_code}")
        response_map = json.loads(response.text)
        if "code" in response_map:
            if 0 == int(response_map["code"]):
                return response_map["data"] if "data" in response_map else response_map
            else:
                raise BitgetFutureHttpsException(
                    f"Code: {response_map['code']}, HTTP {response.status_code}"
                )
        else:
            return response_map
