import asyncio

import pytest
from fastapi.testclient import TestClient

from app.core.security import verify_api_key


class TestSecurityAuth:
    def test_verify_api_key_with_valid_key(self):
        """Valid API key should pass through."""
        result = asyncio.run(verify_api_key("dev-api-key-change-me"))
        assert result == "dev-api-key-change-me"

    def test_verify_api_key_with_none(self):
        """Missing API key should raise 401."""
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            asyncio.run(verify_api_key(None))

        assert exc.value.status_code == 401
        assert exc.value.detail["code"] == "MISSING_API_KEY"

    def test_verify_api_key_with_wrong_key(self):
        """Invalid API key should raise 401."""
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            asyncio.run(verify_api_key("wrong-key"))

        assert exc.value.status_code == 401
        assert exc.value.detail["code"] == "INVALID_API_KEY"

    def test_protected_endpoints_require_api_key(self, client: TestClient):
        """All protected endpoints should require X-API-Key header."""
        endpoints = [
            ("POST", "/api/v1/face-service/liveness/check"),
            ("POST", "/api/v1/face-service/verify/combined"),
        ]

        for method, path in endpoints:
            response = client.request(method, path, files={"file": ("test.jpg", b"fake", "image/jpeg")})
            assert response.status_code == 401, f"{method} {path} should require API key"
