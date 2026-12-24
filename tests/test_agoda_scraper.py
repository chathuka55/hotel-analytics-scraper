"""Tests for Agoda scraper."""

from datetime import date
from unittest.mock import patch

import pytest

from src.scrapers.agoda import AgodaScraper
from src.storage.csv_storage import CSVStorage


class TestAgodaPriceFallback:
    """Test cases for filling missing prices from the Agoda API."""

    @pytest.fixture
    def scraper(self, temp_dir):
        """Create an AgodaScraper instance."""
        storage = CSVStorage(filepath=str(temp_dir / "agoda_test.csv"))
        return AgodaScraper(storage=storage)

    def _enrich(self, scraper, rows, api_rows):
        """Run enrich_results with a mocked API response."""
        with patch.object(scraper, "scrape_api_fallback", return_value=api_rows):
            return scraper.enrich_results(
                rows, "Colombo", date(2026, 7, 15), date(2026, 7, 16)
            )

    def test_fills_zero_price_from_api(self, scraper):
        """A 0.0 rate set by the parser is replaced by the API price."""
        rows = [{"hotel_name": "Hotel A", "nightly_rate": 0.0, "currency": "USD"}]
        api_rows = [
            {"hotel_name": "Hotel A", "nightly_rate": 150, "currency": "LKR"}
        ]

        result = self._enrich(scraper, rows, api_rows)

        assert result[0]["nightly_rate"] == 150
        assert result[0]["currency"] == "LKR"

    def test_keeps_existing_price(self, scraper):
        """A price found in the HTML is not overwritten by the API."""
        rows = [
            {"hotel_name": "Hotel A", "nightly_rate": 90.0, "currency": "USD"},
            {"hotel_name": "Hotel B", "nightly_rate": 0.0, "currency": "USD"},
        ]
        api_rows = [
            {"hotel_name": "Hotel A", "nightly_rate": 150, "currency": "LKR"},
            {"hotel_name": "Hotel B", "nightly_rate": 200, "currency": "LKR"},
        ]

        result = self._enrich(scraper, rows, api_rows)

        assert result[0]["nightly_rate"] == 90.0
        assert result[0]["currency"] == "USD"
        assert result[1]["nightly_rate"] == 200
