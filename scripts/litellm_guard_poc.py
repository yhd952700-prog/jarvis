"""LiteLLM whole-package POC (face 3). CI runner installs official
litellm==1.116.0 + cachetools==7.1.1 whole (hash-pinned
packaging/ci-litellm-poc-requirements.txt); local quota cannot hold
it. Official usage: litellm.completion / litellm.acompletion with
BOTH module-level injection points set -- litellm.client_session
(sync httpx.Client) and litellm.aclient_session (async
httpx.AsyncClient) -- each backed by httpx.MockTransport standing
in for the Jarvis guarded transport. Injecting only the sync
session (previous POC) left providers whose handlers run async
unproven: a bypass verdict needs both injection points live.
Sync and async hits are counted separately per provider and mode
so the terminal verdict names exactly which path each provider
took. No real keys, no real network: any request not hitting a
MockTransport handler is a guard bypass and is reported as such.
Exit 0 means the POC itself completed with injection proven live
(OpenAI case via a handler); adoption readiness is the printed
verdict, not the exit code.
"""
import asyncio
import json
import sys

import httpx
import litellm

HITS = {"sync": [], "async": []}


def _body(url):
    if "anthropic" in url:
        return {"id": "msg_poc", "type": "message", "role": "assistant",
                "model": "poc", "content": [{"type": "text", "text": "poc-ok"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1}}
    if "/api/chat" in url:  # ollama native chat shape
        return {"model": "poc", "message": {"role": "assistant", "content": "poc-ok"},
                "done": True, "prompt_eval_count": 1, "eval_count": 1}
    if "/api/generate" in url:  # ollama native generate shape
        return {"model": "poc", "response": "poc-ok", "done": True,
                "prompt_eval_count": 1, "eval_count": 1}
    return {"id": "chatcmpl-poc", "object": "chat.completion", "created": 0,
            "model": "poc",
            "choices": [{"index": 0,
                         "message": {"role": "assistant", "content": "poc-ok"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}


def _handler(kind):
    def handler(request):
        HITS[kind].append(str(request.url))
        return httpx.Response(200, json=_body(str(request.url)))
    return handler


CASES = [("openai/gpt-4o-mini", "https://api.openai.com/v1"),
         ("deepseek/deepseek-chat", "https://api.deepseek.com/v1"),
         ("anthropic/claude-3-5-sonnet-20241022", "https://api.anthropic.com"),
         ("ollama/llama3", "http://127.0.0.1:11434")]


def _record(results, mode, model, before, resp=None, exc=None):
    sync_hits = HITS["sync"][before[0]:]
    async_hits = HITS["async"][before[1]:]
    entry = {"ok": bool(resp is not None
                        and resp.choices[0].message.content == "poc-ok"),
             "via_injected_guard": bool(sync_hits or async_hits),
             "sync_hits": sync_hits, "async_hits": async_hits}
    if exc is not None:
        entry["error"] = type(exc).__name__
    results[f"{mode}:{model}"] = entry


def _before():
    return (len(HITS["sync"]), len(HITS["async"]))


def main():
    litellm.client_session = httpx.Client(
        transport=httpx.MockTransport(_handler("sync")), follow_redirects=False)
    litellm.aclient_session = httpx.AsyncClient(
        transport=httpx.MockTransport(_handler("async")), follow_redirects=False)
    litellm.telemetry = False
    results = {}
    for model, base in CASES:
        before = _before()
        try:
            resp = litellm.completion(
                model=model, messages=[{"role": "user", "content": "hi"}],
                api_key="poc-test-key", api_base=base, timeout=10, num_retries=0)
            _record(results, "sync", model, before, resp=resp)
        except Exception as exc:  # noqa: BLE001 - POC records, never hides
            _record(results, "sync", model, before, exc=exc)

    async def run_async():
        for model, base in CASES:
            before = _before()
            try:
                resp = await litellm.acompletion(
                    model=model, messages=[{"role": "user", "content": "hi"}],
                    api_key="poc-test-key", api_base=base, timeout=10, num_retries=0)
                _record(results, "async", model, before, resp=resp)
            except Exception as exc:  # noqa: BLE001
                _record(results, "async", model, before, exc=exc)

    asyncio.run(run_async())
    bypass = [k for k, v in results.items() if not v["via_injected_guard"]]
    verdict = {"all_providers_via_injected_guard": not bypass,
               "bypass_cases": bypass,
               "injection_points": ["litellm.client_session",
                                    "litellm.aclient_session"]}
    print(json.dumps({"hits": HITS, "results": results, "verdict": verdict},
                     indent=2))
    sanity = results["sync:openai/gpt-4o-mini"]["via_injected_guard"]
    return 0 if sanity else 1


if __name__ == "__main__":
    sys.exit(main())
