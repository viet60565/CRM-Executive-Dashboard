import os

# Secret Key
SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

# Metadata Database URI
SQLALCHEMY_DATABASE_URI = (
    f"postgresql+psycopg2://"
    f"{os.environ['SUPERSET_META_DB_USER']}:"
    f"{os.environ['SUPERSET_META_DB_PASSWORD']}@"
    f"{os.environ['SUPERSET_META_DB_HOST']}:"
    f"{os.environ['SUPERSET_META_DB_PORT']}/"
    f"{os.environ['SUPERSET_META_DB_NAME']}"
)

# Query & Row Limits
ROW_LIMIT = 5000
SQL_MAX_ROW = 100000

# Redis Caching (optional/standard dev config)
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = os.environ.get("REDIS_PORT", "6379")

CACHE_CONFIG = {
    "CACHE_TYPE": "RedisCache",
    "CACHE_DEFAULT_TIMEOUT": 300,
    "CACHE_KEY_PREFIX": "superset_",
    "CACHE_REDIS_HOST": REDIS_HOST,
    "CACHE_REDIS_PORT": REDIS_PORT,
    "CACHE_REDIS_DB": 1,
}
DATA_CACHE_CONFIG = CACHE_CONFIG

# Feature flags
FEATURE_FLAGS = {
    "ENABLE_TEMPLATE_PROCESSING": True,
    "EMBEDDED_SUPERSET": True,
}

# Public / Anonymous access for embedding & iframe
AUTH_ROLE_PUBLIC = "Public"
PUBLIC_ROLE_LIKE = "Gamma"

# Web Security settings for local docker environment
WTF_CSRF_ENABLED = False
TALISMAN_ENABLED = False
HTTP_HEADERS = {}

