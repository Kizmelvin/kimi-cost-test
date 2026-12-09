import json
import os
from openai import OpenAI

client = OpenAI(
    base_url="https://llm.chutes.ai/v1",
    api_key=os.environ["CHUTES_API_KEY"],
)


# A real tool: it lists the files in the folder you run this script from.
def list_files():
    return sorted(name for name in os.listdir(".") if os.path.isfile(name))


tools = [{
    "type": "function",
    "function": {
        "name": "list_files",
        "description": "List the files in the user's current folder.",
        "parameters": {"type": "object", "properties": {}},
    },
}]

messages = [{
    "role": "user",
    "content": "Which Python files are in my current folder, and how many are there?",
}]

# 1. Ask the question and tell the model about the tool
response = client.chat.completions.create(
    model="moonshotai/Kimi-K2.7-Code",
    messages=messages,
    tools=tools,
    max_tokens=4096,
    temperature=1.0,
)
message = response.choices[0].message
print("Call 1 finish_reason:", response.choices[0].finish_reason)

if message.tool_calls:
    # 2. Keep the model's message, including its reasoning, in the conversation
    messages.append(message.model_dump(exclude_none=True))

    # 3. Run the tool the model asked for and send back the real result
    for call in message.tool_calls:
        print("Model asked to run:", call.function.name)
        result = list_files()
        print("Tool returned:", result)
        messages.append({
            "role": "tool",
            "tool_call_id": call.id,
            "content": json.dumps(result),
        })

    # 4. Ask again, so the model can answer using the tool result
    response = client.chat.completions.create(
        model="moonshotai/Kimi-K2.7-Code",
        messages=messages,
        tools=tools,
        max_tokens=4096,
        temperature=1.0,
    )
    print("Call 2 finish_reason:", response.choices[0].finish_reason)

print("Answer:", response.choices[0].message.content)
print("Tokens used:", response.usage.total_tokens)
