import pytest

from tools.europe_pmc import search_publications


def test_empty_query():
    # check empty query input
    with pytest.raises(ValueError):
        search_publications(query="")


def test_invalid_max_results():
    # check no over max limit
    with pytest.raises(ValueError):
        search_publications(query="metformin and diabetes", max_results=100_000)


def test_successful_search(monkeypatch):
    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"hitCount": 1, 
                    "resultList": {
                        "result": [{"id": "12345", "source": "MED", "title": "Example study", "pubYear": "2025"}]
                        }
                    }
    #
    monkeypatch.setattr("tools.europe_pmc.requests.get", lambda *args, **kwargs: MockResponse())
    result = search_publications(query="metformin", max_results=2)
    #
    assert result.total_hits == 1
    assert len(result.publications) == 1
    assert result.publications[0].publication_year == 2025
