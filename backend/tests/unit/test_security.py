"""
Unit tests for security utilities.
"""

from __future__ import annotations

import pytest

from backend.app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_password_returns_string(self):
        result = hash_password("TestPassword123!")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_verify_password_correct(self):
        password = "TestPassword123!"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        hashed = hash_password("TestPassword123!")
        assert verify_password("WrongPassword", hashed) is False

    def test_different_hashes_for_same_password(self):
        password = "TestPassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2

    def test_verify_different_passwords(self):
        hashed = hash_password("Password1!")
        assert verify_password("Password2!", hashed) is False


class TestJWTTokens:
    def test_create_access_token(self):
        token = create_access_token({"sub": "user-123", "org": "org-456"})
        assert isinstance(token, str)
        assert len(token) > 0

    def test_decode_access_token(self):
        payload = {"sub": "user-123", "org": "org-456"}
        token = create_access_token(payload)
        decoded = decode_token(token)
        assert decoded is not None
        assert decoded["sub"] == "user-123"
        assert decoded["org"] == "org-456"
        assert decoded["type"] == "access"

    def test_create_refresh_token(self):
        token = create_refresh_token({"sub": "user-123"})
        assert isinstance(token, str)
        decoded = decode_token(token)
        assert decoded is not None
        assert decoded["type"] == "refresh"

    def test_decode_invalid_token(self):
        result = decode_token("invalid.token.here")
        assert result is None

    def test_decode_empty_token(self):
        result = decode_token("")
        assert result is None

    def test_decode_tampered_token(self):
        token = create_access_token({"sub": "user-123"})
        tampered = token[:-5] + "XXXXX"
        result = decode_token(tampered)
        assert result is None
