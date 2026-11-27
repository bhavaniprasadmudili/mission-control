import base64, secrets
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
k = ec.generate_private_key(ec.SECP256R1())
priv = b64(k.private_numbers().private_value.to_bytes(32, "big"))
pub = b64(k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
print(f"""PYTHON_VERSION=3.12.3
DATABASE_URL=postgresql+psycopg://neondb_owner:PASTE_NEW_PASSWORD@ep-summer-frog-b4lz7n1x-pooler.c-6.us-east-2.aws.neon.tech/neondb?sslmode=require
SECRET_KEY={secrets.token_urlsafe(48)}
CRON_TOKEN={secrets.token_urlsafe(32)}
CORS_ORIGINS=http://localhost:5173
DEFAULT_TIMEZONE=Asia/Kolkata
MAX_UPLOAD_MB=10
LLM_PROVIDERS=gemini
VAPID_PUBLIC_KEY={pub}
VAPID_PRIVATE_KEY={priv}
VAPID_SUBJECT=mailto:bmudili918@gmail.com""")
