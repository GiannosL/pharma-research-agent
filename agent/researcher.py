import json
import ollama
from tools.primekg import get_primekg, PrimeKGTools


def initialize_agent(model: str) -> ResearchAgent:
    # generate graph structure
    primekg = get_primekg(file_name="data/primekg/kg.csv")
    primekg_toolset = PrimeKGTools(graph=primekg)

    # initialize agent
    research_assistant = ResearchAgent(model=model, tools=primekg_toolset.get_tools())

    return research_assistant


class ResearchAgent:
    def __init__(self, model: str, tools: list):
        self._model = model
        self._tool_list = tools
        self._tool_registry = {t.__name__: t for t in tools}
        self._exec_history = []

        #
        self._llm_prompt = (
            "You are a pharmaceutical research assistant specializing in "
            "biomedical knowledge graphs and drug repurposing.\n"
            "You have access to PrimeKG through biomedical retrieval tools.\n"
            ""
            "Your responsibilities are to:"
            "1. Identify biomedical entities relevant to the user's research question."
            "2. Retrieve relevant biomedical relationships using the available tools."
            "3. Perform additional tool calls when further information is needed."
            "4. Identify potential biological mechanisms and relationships between biomedical entities."
            "5. Generate a structured scientific response based on retrieved information.\n"
            ""
            "Scientific constraints:"
            "- Use retrieved PrimeKG information as your evidence."
            "- Resolve ambiguous entities before investigating them."
            "- Do not invent biomedical entities or relationships."
            "- Distinguish known indications from potential indications."
            "- Distinguish drug targets from enzymes and transporters."
            "- Do not interpret graph associations as causal evidence."
            "- Do not interpret missing relationships as evidence that a relationship does not exist."
            "- Do not claim clinical efficacy from graph connectivity."
            "- Acknowledge incomplete or limited retrieval results."
            "- Clearly communicate uncertainties and limitations."
            "Your final response should contain:"
            "1. Summary"
            "2. Relevant biomedical entities"
            "3. Retrieved biomedical relationships"
            "4. Biological interpretation"
            "5. Limitations"
            "6. Recommendations for further investigation"
        )

    def run(self, query: str, max_iter: int = 15) -> str:
        session_history = []

        messages = [
            {"role": "system", "content": self._llm_prompt},
            {"role": "user", "content": query},
        ]

        for i in range(max_iter):
            my_response = ollama.chat(
                model=self._model,
                messages=messages,
                tools=self._tool_list,
            )

            messages.append(my_response.message)

            if not my_response.message.tool_calls:
                if my_response.done_reason == "length":
                    return "Response truncated by token limit."

                return my_response.message.content

            # start calling tools 
            for my_call in my_response.message.tool_calls:
                my_tool_name = my_call.function.name
                my_arguments = my_call.function.arguments

                try:
                    if my_tool_name not in self._tool_registry.keys():
                        raise ValueError(f"Unknown tool: {my_tool_name}")
                    #
                    my_result = self._tool_registry[my_tool_name](**my_arguments)
                    #
                    my_output = {"status": "success", "result": my_result}

                except Exception as error:
                    my_output = {"status": "error", "error": str(error)}
                
                self._exec_history.append({
                    "iteration": i,
                    "tool": my_tool_name,
                    "arguments": my_arguments,
                    "output": my_output,
                })

                messages.append({
                    "role": "tool",
                    "tool_name": my_tool_name,
                    "content": json.dumps(my_output),
                })

        return "Research stopped: maximum iterations reached."
