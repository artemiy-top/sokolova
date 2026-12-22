import os

# Значения по умолчанию, чтобы unit-тесты шли без .env и без базы
os.environ.setdefault("DATABASE_URL", "postgresql://subs:subs@127.0.0.1:5435/subscriptions")
os.environ.setdefault("SECRET_KEY", "test-secret-key-0123456789abcdef0123")
