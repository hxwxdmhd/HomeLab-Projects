import pytest
from hkm_task_hub.store import TaskStore
from hkm_task_hub.auth import Principal, PolicyError

@pytest.fixture
def setup():
    db = TaskStore("sqlite+pysqlite:///:memory:")
    return db, Principal("operator", "operator"), Principal("worker", "worker"), Principal("verifier", "verifier"), Principal("cloud_worker", "cloud_worker"), Principal("cloud_reader", "cloud_reader")


def new(db, op, **kwargs):
    return db.capture(op, title="MCP integration", project="hkm", **kwargs)


def ready_local(db, op):
    t = new(db, op, acceptance_criteria="PASS: health endpoint has expected response")
    return db.delegate(op, t["id"], owner="worker", route="local")


def test_capture_unread_and_idempotent(setup):
    db, op, *_ = setup
    a = new(db, op, source_system="chat", source_ref="turn123")
    b = new(db, op, source_system="chat", source_ref="turn123")
    assert a["status"] == "inbox" and a["attention"] == "unread"
    assert not a["duplicate"] and b["duplicate"] and a["id"] == b["id"]
    assert len(db.list(op)) == 1


def test_fingerprint_deduplication_without_source_ref(setup):
    db, op, *_ = setup
    assert new(db, op)["id"] == new(db, op)["id"]


def test_cloud_read_no_private_items(setup):
    db, op, _, _, cloud_worker, cloud_reader = setup
    private = new(db, op)
    public = db.capture(op, title="Approved for cloud", sensitivity="CLOUD_SAFE")
    assert [x["id"] for x in db.list(cloud_reader)] == [public["id"]]
    for p in [cloud_reader, cloud_worker]:
        with pytest.raises(PolicyError, match="Task not found"):
            db.get(p, private["id"])
        with pytest.raises(PolicyError):
            db.audit(p, private["id"])


def test_cloud_cannot_capture_or_edit(setup):
    db, op, _, _, cw, cr = setup
    t = new(db, op, sensitivity="CLOUD_SAFE")
    with pytest.raises(PolicyError):
        db.capture(cw, title="Injected")
    with pytest.raises(PolicyError):
        db.update(cw, t["id"], title="Hijack")
    with pytest.raises(PolicyError):
        db.acknowledge(cr, t["id"], "seen")


def test_delegate_requires_criteria_and_safe_classification(setup):
    db, op, *_ = setup
    t = new(db, op)
    with pytest.raises(PolicyError, match="Explicitly"):
        db.delegate(op, t["id"], owner="cloud_worker", route="foundry")
    with pytest.raises(PolicyError, match="Acceptance"):
        db.delegate(op, t["id"], owner="worker", route="local")
    db.update(op, t["id"], acceptance_criteria="Unit tests pass")
    x = db.delegate(op, t["id"], owner="worker", route="local")
    assert x["status"] == "ready"


def test_worker_only_owns_its_assignment_and_cannot_set_done(setup):
    db, op, worker, verifier, *_ = setup
    t = ready_local(db, op)
    with pytest.raises(TypeError):
        db.update(op, t["id"], status="done")
    wrong = Principal("worker", "other-worker")
    with pytest.raises(PolicyError):
        db.claim(wrong, t["id"])
    db.claim(worker, t["id"])
    with pytest.raises(PolicyError):
        db.verify(worker, t["id"], passed=True, check_type="test", check_ref="abc", rationale="ok")


def test_failed_worker_can_block_and_operator_requeue(setup):
    db, op, worker, verifier, *_ = setup
    item = ready_local(db, op)
    db.claim(worker, item["id"])
    with pytest.raises(PolicyError):
        db.block(Principal("worker", "intruder"), item["id"], reason="Not my task")
    stopped = db.block(worker, item["id"], reason="Ollama offline")
    assert stopped["status"] == "blocked"
    with pytest.raises(PolicyError):
        db.verify(verifier, item["id"], passed=True,
                  check_type="test", check_ref="claim", rationale="no")
    reopened = db.delegate(op, item["id"], owner="worker", route="local")
    assert reopened["status"] == "ready"

def test_complete_lifecycle_done_only_by_verifier(setup):
    db, op, worker, verifier, *_ = setup
    t = ready_local(db, op)
    db.claim(worker, t["id"])
    review = db.submit(worker, t["id"], summary="Completed", evidence=[{"type": "test", "ref": "ci/run/42"}])
    assert review["status"] == "review"
    with pytest.raises(PolicyError):
        db.delegate(op, t["id"], owner="worker", route="local")
    done = db.verify(verifier, t["id"], passed=True, check_type="test", check_ref="ci/run/42", rationale="Independent execution succeeded")
    assert done["status"] == "done" and done["verified_by"] == "verifier"
    assert [e["action"] for e in db.audit(op, t["id"])] == ["verified", "submitted", "claimed", "delegated", "captured"]
    with pytest.raises(PolicyError):
        db.update(op, t["id"], title="silently modify")


def test_verifier_failure_requires_rework(setup):
    db, op, worker, verifier, *_ = setup
    t = ready_local(db, op)
    db.claim(worker, t["id"])
    db.submit(worker, t["id"], summary="Maybe done", evidence=[{"type": "log", "ref": "file://test.log"}])
    x = db.verify(verifier, t["id"], passed=False, check_type="test", check_ref="ci/failure/12", rationale="Fail")
    assert x["status"] == "changes_needed"
    y = db.delegate(op, t["id"], owner="worker", route="codex")
    assert y["status"] == "ready" and y["evidence"] == []


def test_operator_ack_and_version_conflict(setup):
    db, op, *_ = setup
    t = new(db, op)
    new_t = db.acknowledge(op, t["id"], "needs_discussion")
    assert new_t["attention"] == "needs_discussion"
    with pytest.raises(PolicyError, match="Version"):
        db.update(op, t["id"], priority=1, expected_version=1)


def test_cloud_worker_lifecycle_does_not_read_local(setup):
    db, op, _, verifier, cloud_worker, cloud_reader = setup
    t = new(db, op, sensitivity="CLOUD_SAFE", acceptance_criteria="Has successful linter run")
    d = db.delegate(op, t["id"], owner="cloud_worker", route="foundry")
    assert d["status"] == "ready"
    db.claim(cloud_worker, t["id"])
    with pytest.raises(PolicyError):
        db.verify(cloud_worker, t["id"], passed=True, check_type="test", check_ref="run", rationale="test")
    db.submit(cloud_worker, t["id"], summary="Lint passes", evidence=[{"type": "test", "ref": "ci/run"}])
    assert db.verify(verifier, t["id"], passed=True, check_type="test", check_ref="ci/review", rationale="Checked")["status"] == "done"
    assert db.list(cloud_reader)[0]["id"] == t["id"]


def test_private_finance_restricted(setup):
    db, op, *_ = setup
    t = db.capture(op, title="Financial personal", source_system="private_finance", acceptance_criteria="Verified locally")
    with pytest.raises(PolicyError):
        db.delegate(op, t["id"], owner="cloud_worker", route="foundry")


def test_pagination_stable_role_filtered_and_bounded(setup):
    db, operator, _, _, _, cloud = setup
    for i in range(7):
        db.capture(operator, title=f"Page task {i}", project="hkm", source_system="test_pages",
                   source_ref=f"page-{i}", sensitivity="CLOUD_SAFE" if i % 2 else "LOCAL_ONLY")
    full = db.list(operator, limit=20)
    paged = [*db.list(operator, limit=3, offset=0),
             *db.list(operator, limit=3, offset=3),
             *db.list(operator, limit=3, offset=6)]
    assert [t["id"] for t in full] == [t["id"] for t in paged]
    assert len({t["id"] for t in paged}) == 7
    assert db.list(operator, limit=2, offset=7) == []
    visible = db.list(cloud, limit=2, offset=0) + db.list(cloud, limit=2, offset=2)
    assert len(visible) == 3
    assert all(t["sensitivity"] == "CLOUD_SAFE" for t in visible)
    for bad in (-1, 100001):
        with pytest.raises(PolicyError):
            db.list(operator, offset=bad)
