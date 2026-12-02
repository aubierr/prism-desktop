"""DPAPI sealing of the Windows token file (fork feature)."""

import os

import pytest

from core import token_storage as ts

pytestmark = pytest.mark.usefixtures("no_keyring")

windows_only = pytest.mark.skipif(os.name != "nt", reason="DPAPI is Windows-only")


def store_as_fernet(monkeypatch, token):
    """Write a token the way older versions did on Windows (machine-key Fernet)."""
    with monkeypatch.context() as m:
        m.setattr(ts.sys, "platform", "linux")
        ts.store_token(token)


@windows_only
def test_windows_file_is_sealed_with_dpapi(config_dir):
    ts.store_token("abc123")
    data = (config_dir / ".ha_token.enc").read_bytes()
    assert data.startswith(ts._DPAPI_MAGIC)
    assert b"abc123" not in data
    assert not (config_dir / ".ha_token.salt").exists()
    assert ts.load_token() == "abc123"


@windows_only
def test_old_machine_key_file_is_moved_to_dpapi(config_dir, monkeypatch):
    store_as_fernet(monkeypatch, "legacy-token")
    enc = config_dir / ".ha_token.enc"
    assert not enc.read_bytes().startswith(ts._DPAPI_MAGIC)

    assert ts.load_token() == "legacy-token"

    assert enc.read_bytes().startswith(ts._DPAPI_MAGIC)
    assert not (config_dir / ".ha_token.salt").exists()
    assert ts.load_token() == "legacy-token"


@windows_only
def test_tampered_dpapi_file_loads_as_empty(config_dir):
    ts.store_token("abc123")
    enc = config_dir / ".ha_token.enc"
    enc.write_bytes(enc.read_bytes()[:-8] + b"tampered")
    assert ts.load_token() == ""


@windows_only
def test_dpapi_failure_falls_back_to_machine_key(config_dir, monkeypatch):
    def broken(_data):
        raise OSError("DPAPI unavailable")

    monkeypatch.setattr(ts, "_dpapi_protect", broken)
    ts.store_token("abc123")

    assert not (config_dir / ".ha_token.enc").read_bytes().startswith(ts._DPAPI_MAGIC)
    assert ts.load_token() == "abc123"  # the failed re-seal does not lose the token


def test_dpapi_is_never_used_off_windows(monkeypatch):
    def forbidden(_data):
        raise AssertionError("DPAPI called off Windows")

    monkeypatch.setattr(ts, "_dpapi_protect", forbidden)
    monkeypatch.setattr(ts, "_dpapi_unprotect", forbidden)
    store_as_fernet(monkeypatch, "abc123")
    with monkeypatch.context() as m:
        m.setattr(ts.sys, "platform", "linux")
        assert ts.load_token() == "abc123"
