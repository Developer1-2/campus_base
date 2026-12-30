import hashlib
import hmac
import json
import base64
import time
from dataclasses import dataclass
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from core.config import settings


@dataclass
class EversendResponse:
    reference: str
    payment_link_or_prompt: str


class EversendClient:
    _token: str | None = None
    _token_expires_at: float = 0

    def __init__(self) -> None:
        if not settings.eversend_client_id or not settings.eversend_client_secret:
            raise ValueError("EVERSEND_CLIENT_ID and EVERSEND_CLIENT_SECRET must be configured")
        self.base_url = settings.eversend_api_base_url.rstrip("/")
        self.client_id = settings.eversend_client_id
        self.client_secret = settings.eversend_client_secret

    def _fetch_token(self) -> str:
        request = Request(
            urljoin(self.base_url + "/", "auth/token"),
            headers={"clientId": self.client_id, "clientSecret": self.client_secret},
            method="GET",
        )
        try:
            with urlopen(request) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8")
            raise RuntimeError(f"Eversend token request failed: {exc.code} {body}")

        token = result if isinstance(result, str) else result.get("access_token", result.get("token"))
        if not isinstance(token, str) or not token.strip():
            raise RuntimeError("Eversend token response did not contain a valid token")

        expires_at = time.time() + 900
        parts = token.split(".")
        if len(parts) == 3:
            try:
                payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
                if isinstance(payload.get("exp"), (int, float)):
                    expires_at = float(payload["exp"])
            except (ValueError, TypeError, json.JSONDecodeError):
                pass

        EversendClient._token = token
        EversendClient._token_expires_at = expires_at - 30
        return token

    def _get_token(self, force_refresh: bool = False) -> str:
        if not force_refresh and EversendClient._token and time.time() < EversendClient._token_expires_at:
            return EversendClient._token
        return self._fetch_token()

    def _request(self, path: str, data: dict[str, object], retry_on_unauthorized: bool = True) -> dict[str, object]:
        url = urljoin(self.base_url + "/", path.lstrip("/"))
        payload = json.dumps(data).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._get_token()}",
        }
        request = Request(url, data=payload, headers=headers, method="POST")
        try:
            with urlopen(request) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 401 and retry_on_unauthorized:
                self._get_token(force_refresh=True)
                return self._request(path, data, retry_on_unauthorized=False)
            body = exc.read().decode("utf-8")
            raise RuntimeError(f"Eversend request failed: {exc.code} {body}")

    def create_collection(self, amount: float, provider: str, phone_number: str | None = None) -> EversendResponse:
        body = {
            "amount": amount,
            "currency": "UGX",
            "provider": provider,
        }
        if phone_number:
            body["phone_number"] = phone_number
        result = self._request("collections", body)
        reference = str(result.get("reference", result.get("transaction_id", "")))
        prompt = str(result.get("payment_link", result.get("checkout_url", "")))
        return EversendResponse(reference=reference, payment_link_or_prompt=prompt)

    def create_payout(self, amount: float, provider: str, phone_number: str) -> EversendResponse:
        result = self._request(
            "payouts",
            {
                "amount": amount,
                "currency": "UGX",
                "provider": provider,
                "phone_number": phone_number,
            },
        )
        reference = str(result.get("reference", result.get("transaction_id", "")))
        prompt = str(result.get("status", "pending"))
        return EversendResponse(reference=reference, payment_link_or_prompt=prompt)

    def verify_webhook(self, signature: str, payload: bytes) -> bool:
        if not settings.eversend_webhook_secret:
            return False
        computed = hmac.new(settings.eversend_webhook_secret.encode("utf-8"), payload, hashlib.sha512).hexdigest()
        return hmac.compare_digest(computed, signature)
