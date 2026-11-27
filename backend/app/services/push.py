import json

from ..config import get_settings


def send_push(sub, payload: dict) -> str:
    """-> 'ok' | 'gone' (subscription expired, delete it) | 'error'."""
    s = get_settings()
    if not s.vapid_private_key:
        return "error"
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return "error"
    try:
        webpush(
            subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            data=json.dumps(payload),
            vapid_private_key=s.vapid_private_key,
            vapid_claims={"sub": s.vapid_subject},
            ttl=3600,
        )
        return "ok"
    except WebPushException as e:
        code = getattr(getattr(e, "response", None), "status_code", None)
        return "gone" if code in (404, 410) else "error"
    except Exception:
        return "error"
