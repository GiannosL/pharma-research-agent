import requests

from schemas.publication import Publication, LiteratureSearchResults

EUROPE_PMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


def search_publications(query: str, max_results: int = 10) -> LiteratureSearchResults:
    """
    Search PMC for scientific publications matching a biomedical search query.

    Args:
        query: Input query for search.
        max_results: Maximum number of publications to retrieve.
    
    Results:
        LiteratureSerachResults object with retrieved publications.
    """
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not (1 <= max_results <= 1_000):
        raise ValueError("Argument 'max_results' must be between 1 and 1,000.")

    # search parameters
    params = {
        "query": query,
        "format": "json",
        "resultType": "core",
        "pageSize": max_results,
    }

    # fetch articles
    try:
        response = requests.get(EUROPE_PMC_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        raise RuntimeError(f"Europe PMC request failed: {e}") from e

    # store publication info
    publications = []
    for my_record in data["resultList"]["result"]:
        my_publication = Publication(
            publication_id=my_record.get("id"),
            source=my_record.get("source"),
            title=my_record.get("title") or "Unknown",
            abstract=my_record.get("abstractText"),
            publication_year=my_record.get("pubYear"),
            doi=my_record.get("doi"),
            url=f"https://europepmc.org/article/{my_record['source']}/{my_record['id']}",
        )
        publications.append(my_publication)

    return LiteratureSearchResults(query=query, database="Europe PMC", total_hits=data["hitCount"], publications=publications)
