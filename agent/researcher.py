import json
import ollama


class ResearchAgent:
    def __init__(self, model: str, tools: list):
        self._model = model
        self._tool_list = tools
        self._tool_registry = {t.__name__: t for t in tools}
        self._exec_history = []

        #
        self._llm_prompt = ""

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
