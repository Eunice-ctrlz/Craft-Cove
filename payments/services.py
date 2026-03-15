import base64
import json
from datetime import datetime
from urllib import error, request

from django.conf import settings
from django.urls import reverse


def _build_basic_auth_header() -> str:
    credential = f"{settings.DARAJA_CONSUMER_KEY}:{settings.DARAJA_CONSUMER_SECRET}"
    encoded = base64.b64encode(credential.encode("utf-8")).decode("utf-8")
    return f"Basic {encoded}"


def fetch_access_token() -> str:
    token_endpoint = f"{settings.DARAJA_BASE_URL}/oauth/v1/generate?grant_type=client_credentials"
    req = request.Request(token_endpoint, method="GET")
    req.add_header("Authorization", _build_basic_auth_header())

    with request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["access_token"]


def initiate_stk_push(order, phone_number: str, callback_absolute_url: str) -> dict:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    passkey_raw = f"{settings.DARAJA_SHORTCODE}{settings.DARAJA_PASSKEY}{timestamp}"
    password = base64.b64encode(passkey_raw.encode("utf-8")).decode("utf-8")
    token = fetch_access_token()

    payload = {
        "BusinessShortCode": settings.DARAJA_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(order.total_amount),
        "PartyA": phone_number,
        "PartyB": settings.DARAJA_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_absolute_url,
        "AccountReference": f"ORDER-{order.id}",
        "TransactionDesc": f"Craft Cove order {order.id}",
    }

    stk_endpoint = f"{settings.DARAJA_BASE_URL}/mpesa/stkpush/v1/processrequest"
    req = request.Request(
        stk_endpoint,
        method="POST",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )

    with request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def safe_initiate_stk_push(order, phone_number: str, callback_absolute_url: str) -> tuple[bool, dict]:
    try:
        response = initiate_stk_push(order, phone_number, callback_absolute_url)
        return True, response
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8") if exc.fp else str(exc)
        provider_message = body
        try:
            parsed = json.loads(body)
            provider_message = parsed.get("errorMessage") or parsed.get("ResponseDescription") or body
        except json.JSONDecodeError:
            pass
        return False, {"error": "http_error", "details": provider_message, "raw": body}
    except Exception as exc:  # noqa: BLE001
        return False, {"error": "unexpected_error", "details": str(exc)}
