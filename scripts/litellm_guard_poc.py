"""LiteLLM whole-package POC (face 3). CI runner installs official
litellm==1.116.0 whole; local quota cannot hold it. Official usage:
litellm.completion + client_session injection (httpx MockTransport
stands in for Jarvis guarded transport). No real keys/network."""
import json
import sys

import httpx
import litellm

HITS = []
def handler(request):
    HITS.append(str(request.url))
    if "anthropic" in str(request.url):
        body = {"id":"msg_poc","type":"message","role":"assistant","model":"poc","content":[{"type":"text","text":"poc-ok"}],"stop_reason":"end_turn","usage":{"input_tokens":1,"output_tokens":1}}
    else:
        body = {"id":"chatcmpl-poc","object":"chat.completion","created":0,"model":"poc","choices":[{"index":0,"message":{"role":"assistant","content":"poc-ok"},"finish_reason":"stop"}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}
    return httpx.Response(200, json=body)
def main():
    litellm.client_session = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False)
    litellm.telemetry = False
    cases = [("openai/gpt-4o-mini","https://api.openai.com/v1"),("deepseek/deepseek-chat","https://api.deepseek.com/v1"),("anthropic/claude-3-5-sonnet-20241022","https://api.anthropic.com"),("ollama/llama3","http://127.0.0.1:11434")]
    results = {}
    for model, base in cases:
        before = len(HITS)
        try:
            resp = litellm.completion(model=model, messages=[{"role":"user","content":"hi"}], api_key="poc-test-key", api_base=base, timeout=10, num_retries=0)
            results[model] = {"ok": resp.choices[0].message.content == "poc-ok", "via_injected_client": len(HITS) > before}
        except Exception as exc:
            results[model] = {"ok": False, "via_injected_client": len(HITS) > before, "error": type(exc).__name__}
    print(json.dumps({"hits": HITS, "results": results}, indent=2))
    return 0 if results["openai/gpt-4o-mini"]["via_injected_client"] else 1
if __name__ == "__main__":
    sys.exit(main())
