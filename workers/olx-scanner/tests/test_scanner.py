
import asyncio

import pytest

from app.services.scanner import OLXScanner


@pytest.fixture
def scanner():
    return OLXScanner()


def test_successful_observation(scanner, monkeypatch):
    async def fake_observe_listing(listing):
        return {"status": "observed"}

    monkeypatch.setattr(
        "app.services.scanner.parser.parse",
        lambda raw: {"external_id": raw["external_id"]},
    )
    monkeypatch.setattr(
        "app.services.scanner.api_client.observe_listing",
        fake_observe_listing,
    )

    result = asyncio.run(
        scanner.process_listings([
            {"external_id": "TEST-001"},
        ])
    )

    assert result["discovered"] == 1
    assert result["valid"] == 1
    assert result["observed"] == 1
    assert result["failed"] == 0


def test_multiple_observations(scanner, monkeypatch):
    async def fake_observe_listing(listing):
        return {"status": "observed"}

    monkeypatch.setattr(
        "app.services.scanner.parser.parse",
        lambda raw: {"external_id": raw["external_id"]},
    )
    monkeypatch.setattr(
        "app.services.scanner.api_client.observe_listing",
        fake_observe_listing,
    )

    result = asyncio.run(
        scanner.process_listings([
            {"external_id": "TEST-001"},
            {"external_id": "TEST-002"},
        ])
    )

    assert result["discovered"] == 2
    assert result["observed"] == 2
    assert result["failed"] == 0


def test_invalid_listing_is_counted_as_failed(scanner, monkeypatch):
    monkeypatch.setattr(
        "app.services.scanner.parser.parse",
        lambda raw: None,
    )

    result = asyncio.run(
        scanner.process_listings([
            {"external_id": "INVALID"},
        ])
    )

    assert result["discovered"] == 1
    assert result["valid"] == 0
    assert result["observed"] == 0
    assert result["failed"] == 1


def test_api_error_does_not_stop_scan(scanner, monkeypatch):
    async def fake_observe_listing(listing):
        if listing["external_id"] == "TEST-001":
            raise RuntimeError("API unavailable")

        return {"status": "observed"}

    monkeypatch.setattr(
        "app.services.scanner.parser.parse",
        lambda raw: {"external_id": raw["external_id"]},
    )
    monkeypatch.setattr(
        "app.services.scanner.api_client.observe_listing",
        fake_observe_listing,
    )

    result = asyncio.run(
        scanner.process_listings([
            {"external_id": "TEST-001"},
            {"external_id": "TEST-002"},
        ])
    )

    assert result["discovered"] == 2
    assert result["valid"] == 2
    assert result["observed"] == 1
    assert result["failed"] == 1
