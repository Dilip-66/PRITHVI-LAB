
from app.core.config import Settings, parse_cors_origins


def test_default_settings():
    settings = Settings(_env_file=None)

    assert settings.APP_NAME == "PRITHVI LAB API"
    assert settings.APP_VERSION == "0.1.0"
    assert settings.ENVIRONMENT == "development"
    assert settings.API_V1_PREFIX == "/api/v1"


def test_custom_environment():
    settings = Settings(
        _env_file=None,
        ENVIRONMENT="testing",
    )

    assert settings.ENVIRONMENT == "testing"


def test_parse_cors_origins_strips_trailing_slash_and_whitespace():
    origins = parse_cors_origins(
        " https://prithivx.vercel.app/ , http://localhost:3000/ ,, "
    )

    assert origins == [
        "https://prithivx.vercel.app",
        "http://localhost:3000",
    ]


def test_parse_cors_origins_strips_quotes():
    assert parse_cors_origins('"https://prithivx.vercel.app/"') == [
        "https://prithivx.vercel.app"
    ]


def test_settings_cors_origins_are_normalized():
    settings = Settings(
        _env_file=None,
        CORS_ORIGINS="https://prithivx.vercel.app/",
    )

    assert settings.cors_origins == ["https://prithivx.vercel.app"]

