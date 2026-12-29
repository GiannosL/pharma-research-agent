from agent.researcher import initialize_agent


def main():
    #
    research_assistant = initialize_agent(
        model="qwen3.5:0.8b",
        primekg_file="data/primekg/kg_debug.csv",
        primekg_pkl="data/primekg/graph.pkl",
        )
    
    user_query = """
    Investigate the potential of repurposing metformin for liver fibrosis.

    Identify:
    1. Known indications of metformin.
    2. Molecular targets of metformin.
    3. Proteins associated with liver fibrosis.
    4. Potential shared molecular mechanisms.
    """

    response = research_assistant.run(query=user_query, max_iter=5)
    print(response)

    print("[x] Done! [x]")


if __name__ == "__main__":
    main()
