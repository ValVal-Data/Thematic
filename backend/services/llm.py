import asyncio as asy
from collections.abc import AsyncGenerator

from ollama import Client

import services.rag as rg
import services.tools as tl

client = Client(host="http://ollama:11434")

mod = "thematic_gemma4e4b"

tools = [
    tl.function_to_tool_schema(tl.get_universe_info),
    tl.function_to_tool_schema(tl.get_universe_info_constraint),
    tl.function_to_tool_schema(tl.count_universe_info_constraint),
    tl.function_to_tool_schema(rg.rag),
]

available_tools = {
    "get_universe_info": tl.get_universe_info,
    "get_universe_info_constraint": tl.get_universe_info_constraint,
    "count_universe_info_constraint": tl.count_universe_info_constraint,
    "rag": rg.rag,
}


async def generate(prompt: dict) -> AsyncGenerator[dict]:
    """
    Main function for generating answer based on prompt, while allowing for tool calling

    Parameters:
        prompt (dict[str,list]): User's prompt.

    Returns:
        stream (AsyncGenerator[dict,None])
    """
    msg = prompt["request"]
    yield {"role": "AI", "type": "START", "content": "AI Agent is beginning the plan..."}
    while True:
        try:
            stream = await asy.to_thread(
                client.chat, model=mod, messages=msg, tools=tools, think=True, stream=True
            )
        except Exception as e:
            yield {
                "role": "AI",
                "type": "ERROR",
                "content": "Error passing prompt to llm. " + str(e),
            }
            return
        full_tool_calls = []
        for chunk in stream:
            if chunk.get("message", {}).get("tool_calls"):
                for call in chunk["message"]["tool_calls"]:
                    full_tool_calls.append(
                        {
                            "name": call["function"]["name"],
                            "arguments": call["function"]["arguments"],
                        }
                    )
            content = chunk["message"].get("content")
            if content:
                yield {"role": "AI", "type": "LLM_TOKEN", "content": content}
        if full_tool_calls:
            for call in full_tool_calls:
                tool_name = call["name"]
                tool_args = call["arguments"]
                if tool_name in available_tools:
                    result = await asy.to_thread(available_tools[tool_name], **tool_args)
                else:
                    result = "Unknown tool"
            yield {"role": "AI", "type": "EXECUTING_TOOL", "tool_name": tool_name}
            tool_message = {
                "role": "AI",
                "type": "TOOL_RESULT",
                "tool_name": tool_name,
                "content": str(result),
            }
            msg.append(tool_message)
            yield {
                "role": "API",
                "type": "TOOL_RESULT",
                "tool_name": tool_name,
                "content": str(result),
            }
        else:
            yield {"role": "API", "type": "FINISHED"}
            break
