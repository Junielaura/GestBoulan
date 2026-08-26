import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    APP_ENV = os.getenv("APP_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)
    JWT_TOKEN_LOCATION = ["headers"]
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")]
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_DEFAULT = os.getenv("RATELIMIT_DEFAULT", "120 per minute")
    ACCOUNTING_SALES_CODE = os.getenv("ACCOUNTING_SALES_CODE", "700")
    ACCOUNTING_PURCHASE_CODE = os.getenv("ACCOUNTING_PURCHASE_CODE", "601")
    ACCOUNTING_BANK_CODE = os.getenv("ACCOUNTING_BANK_CODE", "512")
    ACCOUNTING_EXPENSE_CODE = os.getenv("ACCOUNTING_EXPENSE_CODE", "600")
    SWAGGER = {"title": "GestBoulan API", "version": "1.0.0", "openapi": "3.0.0"}


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql://gestboulan:gestboulan@localhost:5432/gestboulan"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL", "postgresql://gestboulan:gestboulan@localhost:5432/gestboulan_test"
    )
    SECRET_KEY = "test-secret-test-secret-test-secret-test"
    JWT_SECRET_KEY = "test-secret-test-secret-test-secret-test"
    RATELIMIT_ENABLED = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    if os.getenv("APP_ENV") == "production":
        if not os.getenv("SECRET_KEY"):
            raise RuntimeError("SECRET_KEY obligatoire en production")
        if not os.getenv("DATABASE_URL"):
            raise RuntimeError("DATABASE_URL obligatoire en production")
        SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")


configs = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
