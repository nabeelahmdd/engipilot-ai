from fastapi import FastAPI
from fastapi.testclient import TestClient

from engipilot_ai.core.config import AuthFeatures
from engipilot_ai.modules.identity.api.v1.routes import (
    build_identity_router,
)


def test_otp_only_capabilities() -> None:
    app = FastAPI()

    features = AuthFeatures(
        email_password=False,
        email_otp=True,
    )

    app.include_router(
        build_identity_router(features),
        prefix="/api/v1",
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/auth/capabilities")

    assert response.status_code == 200

    assert response.json() == {
        "login_methods": ["email_otp"],
        "registration_methods": ["email_otp"],
        "public_registration": True,
        "password_reset": False,
        "password_change": False,
    }


def test_public_registration_disabled() -> None:
    app = FastAPI()

    features = AuthFeatures(
        email_password=True,
        email_otp=True,
        public_registration=False,
    )

    app.include_router(
        build_identity_router(features),
        prefix="/api/v1",
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/auth/capabilities")

    assert response.status_code == 200

    data = response.json()

    assert data["registration_methods"] == []
    assert data["public_registration"] is False
    assert data["login_methods"] == [
        "email_password",
        "email_otp",
    ]
