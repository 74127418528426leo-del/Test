"""Bounded prompt planning, shared by the image and video tasks."""
import json

from hermes_qwen_runtime import BASE_URL, MODEL


RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "media_prompt",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"prompt": {"type": "string"}},
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
}


def plan_media(brief, *, medium, target, direction):
    tool = f"read_{medium}_brief"
    toolset = f"puppy50_{medium}_example"
    from run_agent import AIAgent
    from tools.registry import registry

    reads = []

    def read_brief(args, **_):
        if args != {"part": "brief"}:
            return json.dumps({"error": 'Use part "brief"'})
        reads.append("brief")
        return json.dumps(brief, ensure_ascii=False)

    def constrain_reply(_call_id, name, _args, _result):
        if name == tool and reads == ["brief"]:
            agent.request_overrides.update(
                tools=[], tool_choice="none", response_format=RESPONSE_FORMAT
            )

    registry.register(
        name=tool,
        toolset=toolset,
        schema={
            "name": tool,
            "description": f"Read the subject, composition, and constraints for the {medium}.",
            "parameters": {
                "type": "object",
                "properties": {"part": {"type": "string", "enum": ["brief"]}},
                "required": ["part"],
                "additionalProperties": False,
            },
        },
        handler=read_brief,
    )
    agent = AIAgent(
        provider="custom",
        api_mode="chat_completions",
        base_url=BASE_URL,
        api_key="local-only",
        model=MODEL,
        enabled_toolsets=[toolset],
        skip_context_files=True,
        skip_memory=True,
        skip_background_review=True,
        quiet_mode=True,
        max_iterations=3,
        max_tokens=350,
        run_budget_seconds=150,
        request_overrides={"temperature": 0, "tool_choice": "auto", "timeout": 105},
        tool_complete_callback=constrain_reply,
    )
    if agent.valid_tool_names != {tool}:
        raise RuntimeError("Unexpected Hermes tool availability")
    result = agent.run_conversation(
        f'Read the {medium} brief and return one {target} prompt as JSON with the key "prompt".',
        system_message=(
            f'Call {tool} with part "brief" before answering. Follow its visual constraints. '
            f"Write a vivid English {medium} prompt between 500 and 900 characters. {direction}"
        ),
    )
    calls = result.get("api_calls")
    if result.get("completed") is not True or reads != ["brief"] or type(calls) is not int or calls < 2:
        raise RuntimeError("Hermes did not finish the required tool call and model reply")
    prompt = json.loads(result["final_response"])["prompt"]
    if not isinstance(prompt, str) or not 40 <= len(prompt.strip()) <= 1100:
        raise ValueError("The media prompt must contain 40–1100 characters")
    return {"prompt": prompt.strip(), "tool_reads": reads, "qwen_calls": calls}
