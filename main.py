from pathlib import Path
from tools.europe_pmc import search_publications
from tools.open_targets import get_relationships, get_relations
from schemas.publication import LiteratureSearchResults

# Output directory
DATA_DIR = Path("data/")


def main():
    # make sure output directory is present
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # collect relevant publications
    #search_results = search_publications(query='metformin AND "liver fibrosis"', max_results=5)
    # save publications found
    #save_search_results(results=search_results, file_name="metformin_and_liver_fibrosis.json")

    #
    open_targets_relationships = get_relationships(open_targets=DATA_DIR / "open_targets/")

    print("[x] Done! [x]")


def save_search_results(results: LiteratureSearchResults, file_name: str):
    # validate output file
    output_path = DATA_DIR / file_name

    output_path.write_text(results.model_dump_json(indent=4), encoding="utf-8")


if __name__ == "__main__":
    main()
