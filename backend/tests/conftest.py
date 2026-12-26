import secrets

from app.core.config import settings

# A fresh random signing key for every test run; no key lives in the repository.
settings.secret_key = secrets.token_urlsafe(48)
