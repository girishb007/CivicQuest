import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse


def test_sourced_showcase_media_has_complete_provenance_and_stable_bytes():
    root = Path(__file__).parents[2] / "data/showcase"
    document = json.loads((root / "mumbai-archive-reports.json").read_text())
    assert document["type"] == "CivicQuestSourcedShowcase"
    assert len(document["items"]) == 10
    for item in document["items"]:
        data = (root / item["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == item["sha256"]
        assert item["source_page"].startswith("https://commons.wikimedia.org/")
        license_url = urlparse(item["license_url"])
        assert license_url.scheme == "https"
        assert license_url.hostname in {
            "creativecommons.org", "commons.wikimedia.org", "artlibre.org"
        }
        assert item["creator"] and item["captured_at"] and item["location_precision"]
        assert 18.8 < item["lat"] < 19.4
        assert 72.7 < item["lng"] < 73.1
        assert item["handle"].endswith("_showcase")
