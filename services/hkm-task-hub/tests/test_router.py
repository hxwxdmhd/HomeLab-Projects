from hkm_task_hub.router import suggest_route

def test_routing_defaults_fail_closed():
    base = {"id": "1", "title": "Market price research", "description": "", "sensitivity": "LOCAL_ONLY"}
    result = suggest_route(base)
    assert result["route"] == "local" and not result["actually_dispatched"]


def test_route_to_cloud_only_when_safe():
    t = {"id": "2", "title": "Markt Preisrecherche", "description": "", "sensitivity": "CLOUD_SAFE"}
    r = suggest_route(t)
    assert r["route"] == "perplexity" and r["requires_operator_approval"]


def test_code_stays_local_even_if_cloud_safe():
    t = {"id": "3", "title": "Python API Tests", "description": "", "sensitivity": "CLOUD_SAFE"}
    assert suggest_route(t)["route"] == "codex"
