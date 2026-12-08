from tools.europe_pmc import search_publications


def main():
    #
    search_results = search_publications(query='metformin AND "liver fibrosis"', max_results=5)
    print(search_results)


if __name__ == "__main__":
    main()
