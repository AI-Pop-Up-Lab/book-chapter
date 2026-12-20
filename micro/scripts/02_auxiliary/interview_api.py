"""Shared Azure requests and local checkpoints for notebook 02."""

import hashlib
import json
import os
import threading

from dotenv import load_dotenv
from openai import OpenAI


def azure_client(repo_root):
    load_dotenv(repo_root / ".env")
    return OpenAI(
        base_url=os.environ["AZURE_OPENAI_BASE_URL"].rstrip("/") + "/",
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
    )


def field_schema(sample):
    """Describe scalar fields or a list of turns using one example turn."""
    if isinstance(sample, list):
        return {"type": "array", "items": field_schema(sample[0])}
    if isinstance(sample, dict):
        return {
            "type": "object",
            "properties": {key: field_schema(value) for key, value in sample.items()},
            "required": list(sample),
            "additionalProperties": False,
        }
    types = {bool: "boolean", str: "string", float: "number", int: "integer"}
    return {"type": types[type(sample)]}


def ask(client, model, instructions, text, example, cache_dir, *, schema_name=None):
    """Return one validated JSON object, reusing an identical request on restart."""
    prompt = instructions
    if schema_name is None:
        prompt += "\nReturn only JSON with these keys and types:\n"
        prompt += json.dumps(example, ensure_ascii=False)
    request = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": text},
        ],
    }

    if schema_name is not None:
        request["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "strict": True,
                "schema": field_schema(example),
            },
        }

    # Survey row numbers can change. Key the checkpoint to exactly what we sent.
    key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    path = cache_dir / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    response = client.chat.completions.create(**request)
    choice = response.choices[0]
    if getattr(choice.message, "refusal", None):
        raise ValueError("The model declined this request. No result was cached.")
    if getattr(choice, "finish_reason", "stop") != "stop":
        raise ValueError(f"Incomplete response ({choice.finish_reason}). No result was cached.")
    content = choice.message.content or ""
    content = content.strip().removeprefix("```json").strip("`").strip()
    result = json.loads(content)

    # In particular, a string like "false" must never count as a positive finding.
    if not isinstance(result, dict) or result.keys() != example.keys():
        raise ValueError("Unexpected response fields")
    for field, sample in example.items():
        value = result[field]
        if isinstance(sample, float):
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError(f"Invalid confidence in {field}")
        elif type(value) is not type(sample):
            raise ValueError(f"Unexpected type for {field}")

    # Only complete responses become checkpoints, even if Jupyter is interrupted.
    cache_dir.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f".{threading.get_ident()}.tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)
    return result
