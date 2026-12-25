"""A minimal, read-only AI agent with human approval for each tool call.

Requires ANTHROPIC_API_KEY. API usage is billed separately from Claude subscriptions.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.anthropic.com/v1/messages"
TOOLS = [
    {
        "name": "list_files",
        "description": "List files in the current project directory.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "read_file",
        "description": "Read a UTF-8 text file inside the current project directory.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    },
]


def call_model(key, model, messages):
    payload = json.dumps({
        "model": model,
        "max_tokens": 1024,
        "messages": messages,
        "tools": TOOLS,
    }).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def run_tool(name, arguments, root):
    if name == "list_files":
        return "\n".join(
            str(path.relative_to(root))
            for path in sorted(root.iterdir())
            if path.name != ".git"
        ) or "(empty directory)"
    if name == "read_file":
        relative = arguments.get("path")
        if not isinstance(relative, str) or not relative:
            return "Error: path must be a non-empty string"
        target = (root / relative).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            return "Error: path is outside the project or is not a file"
        if target.stat().st_size > 20_000:
            return "Error: file exceeds the 20 KB read limit"
        try:
            return target.read_text(encoding="utf-8")
        except (UnicodeError, OSError) as exc:
            return f"Error reading file: {exc}"
    return "Error: unknown tool"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", help="What to ask the agent")
    parser.add_argument("--model", required=True, help="Claude API model ID")
    args = parser.parse_args()
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        parser.error("set ANTHROPIC_API_KEY before running")

    root = Path.cwd().resolve()
    messages = [{"role": "user", "content": args.prompt}]
    for _ in range(6):
        result = call_model(key, args.model, messages)
        blocks = result.get("content", [])
        messages.append({"role": "assistant", "content": blocks})
        tool_results = []
        for block in blocks:
            if block.get("type") == "text":
                print(block.get("text", ""))
            elif block.get("type") == "tool_use":
                name = block["name"]
                arguments = block.get("input", {})
                print(f"Tool request: {name}({json.dumps(arguments)})")
                approved = input("Allow this read-only action? [y/N] ").strip().lower() == "y"
                output = run_tool(name, arguments, root) if approved else "Denied by user"
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block["id"],
                    "content": output,
                })
        if not tool_results:
            return
        messages.append({"role": "user", "content": tool_results})
    print("Stopped after six model turns.", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (urllib.error.URLError, json.JSONDecodeError) as exc:
        raise SystemExit(f"API request failed: {exc}") from exc
