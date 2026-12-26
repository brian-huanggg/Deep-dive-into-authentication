from oauth2_demo.client.flow_store import FlowStore


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_a_flow_returns_its_verifier_to_the_session_that_started_it() -> None:
    store = FlowStore(ttl_seconds=60)
    flow = store.start("session-a")

    assert store.consume(flow.state, "session-a") == flow.verifier


def test_a_state_works_only_once() -> None:
    store = FlowStore(ttl_seconds=60)
    flow = store.start("session-a")
    store.consume(flow.state, "session-a")

    assert store.consume(flow.state, "session-a") is None


def test_another_session_cannot_use_or_burn_the_state() -> None:
    store = FlowStore(ttl_seconds=60)
    flow = store.start("session-a")

    assert store.consume(flow.state, "session-b") is None
    assert store.consume(flow.state, "session-a") == flow.verifier


def test_an_unknown_state_is_refused() -> None:
    assert FlowStore(ttl_seconds=60).consume("unknown", "session-a") is None


def test_a_flow_expires() -> None:
    clock = FakeClock()
    store = FlowStore(ttl_seconds=60, clock=clock)
    flow = store.start("session-a")
    clock.now += 61

    assert store.consume(flow.state, "session-a") is None
