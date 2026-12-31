"""ci-cluster shard32: route templates ending in a placeholder.

The generic label judge refuses text ending in ``}``, so
``/v1/goals/{id}`` folded to ``__unmatched__`` -- every templated
endpoint ending in a placeholder lost its bounded label (CI
test_http_latency_garbage_never_crashes_or_poisons red).
endpoint_label now validates template grammar; secret-shaped
literal segments and malformed braces still fold.
"""
from src.common.observability_value import endpoint_label

U = "__unmatched__"


def test_route_template_ending_placeholder_keeps_label():
    for good in ("/v1/goals/{id}", "/files/{path:path}",
                 "/v1/{id}/{id2}", "/v1/{id}.json",
                 "/v1/goals/{goal_id}/tasks/{task_id}/retry",
                 "/health", "/", "/health/", "/{id}"):
        assert endpoint_label(good, U) == good, good
    a = "A" * 30
    for bad in ("/a\r\nInjected: 1", f"/sk-{a}/x", f"/sk-{a}",
                "/v1/{id} ", "/v1/{id", "/v1/{}", "/v1/{123}",
                "v1/{id}", "/v1//{id}", "/v1/{id}?q=1",
                "/v1/{id}#frag", "/v1/{id}\\evil", "", None,
                ["/v1/{id}"], "/v1/{id}}", "/v1/{{id}}"):
        assert endpoint_label(bad, U) == U, bad
