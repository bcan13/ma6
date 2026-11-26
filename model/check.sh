#!/usr/bin/env bash
# `make check-model`: is the local agent model ready for Claude Code?
# Exits non-zero with a plain explanation if not. Run this before `claude`.
set -uo pipefail

MODEL="${MODEL:-bikeshare-coder}"
HOST="${OLLAMA_HOST:-http://localhost:11434}"

if ! command -v ollama >/dev/null 2>&1; then
  echo "FAIL: ollama is not installed. See https://ollama.com/download" >&2; exit 1
fi
if ! curl --connect-timeout 5 --max-time 10 -fsS "$HOST/api/tags" >/dev/null 2>&1; then
  echo "FAIL: no Ollama server at $HOST. Start it with: ollama serve" >&2; exit 1
fi
if ! ollama show "$MODEL" >/dev/null 2>&1; then
  echo "FAIL: model '$MODEL' not built. Run: make model" >&2; exit 1
fi

ctx=$(ollama show "$MODEL" 2>/dev/null | awk '/num_ctx/ {print $2}' | head -1)
if [ -z "$ctx" ] || [ "$ctx" -lt 98304 ]; then
  echo "FAIL: '$MODEL' has num_ctx=${ctx:-unset}; need >= 98304. Rebuild with: make model" >&2; exit 1
fi
if ! ollama show "$MODEL" 2>/dev/null | grep -qi "tools"; then
  echo "WARN: '$MODEL' does not advertise tool support; Claude Code needs it." >&2
fi

# One real request through the Anthropic-compatible endpoint, with a tool,
# so a broken install fails here and not twenty minutes into Step 2.
echo "Checking a real tool call (up to 30 minutes on the local model)..."
if ! resp=$(curl --connect-timeout 5 --max-time 1800 -fsS "$HOST/v1/messages" \
  -H "content-type: application/json" -H "x-api-key: ollama" -H "anthropic-version: 2023-06-01" \
  -d "{\"model\":\"$MODEL\",\"max_tokens\":1024,\"tools\":[{\"name\":\"ping\",\"description\":\"reply tool\",\"input_schema\":{\"type\":\"object\",\"properties\":{}}}],\"messages\":[{\"role\":\"user\",\"content\":\"Call the ping tool now.\"}]}" 2>&1); then
  echo "FAIL: tool-call request failed: $resp" >&2
  exit 1
fi
if ! printf '%s' "$resp" | python3 -c '
import json, sys
try:
    response = json.load(sys.stdin)
    valid = isinstance(response, dict) and any(
        isinstance(block, dict) and block.get("type") == "tool_use"
        and block.get("name") == "ping"
        for block in response.get("content", [])
    )
except (ValueError, TypeError):
    valid = False
sys.exit(0 if valid else 1)
'; then
  echo "FAIL: no ping tool call in the model response." >&2
  echo "      raw: $(printf '%s' "$resp" | head -c 500)" >&2
  exit 1
fi

echo "OK model: $MODEL at $HOST, num_ctx=$ctx, tool call works."
