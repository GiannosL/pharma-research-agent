from agent import DEBUGGING_QUERIES
from agent.researcher import initialize_agent


def main():
    #
    research_assistant = initialize_agent(
        model="qwen3.5:0.8b",
        primekg_file="data/primekg/kg.csv",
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


def debugging_main():
    # initialize research agent
    research_assistant = initialize_agent(
        model="qwen3.5:0.8b",
        primekg_file="data/primekg/kg.csv",
        primekg_pkl="data/primekg/graph.pkl",
        )

    #
    for goal, query in DEBUGGING_QUERIES.items():
        my_response = research_assistant.run(query=query, max_iter=3)

        print("==="*30)
        print(goal)
        print(my_response)
        print("=")
        print("=")

    # save output history from session
    research_assistant.save_message_history(file_dir="output/")


if __name__ == "__main__":
    debugging_main()
