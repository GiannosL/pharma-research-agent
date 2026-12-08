from pydantic import BaseModel


class Publication(BaseModel):
    """ Individual scientific article. """
    publication_id: str
    source: str
    title: str
    abstract: str | None = None
    publication_year: int | None = None
    doi: str | None
    url: str | None = None


class LiteratureSearchResults(BaseModel):
    """ Outcome of literature search for articles. """
    query: str
    database: str
    total_hits: int
    publications: list[Publication]
