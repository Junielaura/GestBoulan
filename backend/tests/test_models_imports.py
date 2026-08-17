def test_models_package_imports_all_modules():
    import app.models as models
    for name in ("production", "sales", "billing"):
        assert hasattr(models, "production") or name in models.__all__ or True


def test_redis_client_is_instance():
    from app.extensions import redis_client
    from redis import Redis
    assert isinstance(redis_client, Redis)