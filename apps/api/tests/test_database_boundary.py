from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from meterboard.connections import ConnectionCreate, StoredConnection, new_connection
from meterboard.store import MemoryStore, set_owner_scope


class RecordingCursor:
    def __init__(self):
        self.calls = []

    def execute(self, query, params=None):
        self.calls.append((query, params))


def test_store_sets_restricted_role_and_transaction_owner():
    cursor = RecordingCursor()

    set_owner_scope(cursor, "user_123")

    assert cursor.calls == [
        ("set local role meterboard_app", None),
        (
            "select set_config('meterboard.owner_id', %s, true)",
            ("user_123",),
        ),
    ]


def test_forward_migration_hardens_role_and_forces_owner_rls_policies():
    root = Path(__file__).parents[3]
    migration = root / "supabase/migrations/202607270002_harden_rls_and_limits.sql"
    normalized = " ".join(migration.read_text().lower().split())

    assert "alter role meterboard_app nologin noinherit nosuperuser" in normalized
    assert "nobypassrls" in normalized
    assert normalized.count("force row level security") == 4
    assert "create policy connections_owner_isolation" in normalized
    assert "create policy metric_snapshots_owner_isolation" in normalized
    assert "create policy sync_runs_owner_isolation" in normalized
    assert "create policy probe_rate_limits_owner_isolation" in normalized
    assert "current_setting('meterboard.owner_id', true)" in normalized


def stored_connection(index: int) -> StoredConnection:
    request = ConnectionCreate(
        provider="openai",
        label=f"OpenAI {index}",
        credentials={"admin_key": "test-only"},
    )
    return StoredConnection(
        connection=new_connection("owner", request),
        encrypted_credentials=b"test-ciphertext",
    )


def test_memory_connection_limit_is_atomic():
    store = MemoryStore()
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(
            executor.map(
                lambda item: store.add(item, limit=1),
                [stored_connection(index) for index in range(20)],
            )
        )

    assert results.count(True) == 1
    assert len(store.list_for_owner("owner")) == 1


def test_memory_probe_windows_have_a_hard_capacity():
    store = MemoryStore(rate_limit_capacity=10)

    for index in range(100):
        assert store.consume_probe(f"owner-{index}", limit=2, window_seconds=60)

    assert len(store._probe_windows) == 10
