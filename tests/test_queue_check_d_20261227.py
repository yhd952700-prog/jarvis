"""queue-check d guards: drop-oldest queues + avatar listener queue."""
import queue



class _EvilInt(int):
    def __int__(self):
        raise RuntimeError("secret-xyz")


def test_bounded_queue_maxsize_judged():
    from src.common.pool_bounds import BoundedDropOldestQueue
    for bad in (True, "5", 5.9, None, float("inf"), {"s": 1}):
        assert BoundedDropOldestQueue(maxsize=bad).maxsize == 256
    assert BoundedDropOldestQueue(maxsize=10**9).maxsize == 10000
    assert BoundedDropOldestQueue(maxsize=_EvilInt(3)).maxsize == 256
    assert BoundedDropOldestQueue(maxsize=3).maxsize == 3


def test_bounded_queue_tampered_maxsize_repaired():
    from src.common.pool_bounds import BoundedDropOldestQueue
    q = BoundedDropOldestQueue(maxsize=2)
    q.maxsize = 0  # stdlib reads <=0 as unbounded
    for i in range(5):
        q.put(i)
    assert q.qsize() == 2
    q.maxsize = "x"
    q.put(9)  # must not crash producer
    assert q.qsize() == 2


def test_voice_put_drop_oldest_tampered_and_broken():
    from src.voice.session import _put_drop_oldest
    inbox = queue.Queue(maxsize=2)
    inbox.maxsize = 0  # tampered: stdlib reads unbounded
    for i in range(60):
        _put_drop_oldest(inbox, i)
    assert inbox.maxsize == 50  # repaired to judged inbox bound
    assert inbox.qsize() == 50

    class Broken:
        maxsize = 2
        def put_nowait(self, item):
            raise queue.Full
        def get_nowait(self):
            raise queue.Empty
    _put_drop_oldest(Broken(), 1)  # must return, not spin forever

    class Evil:
        maxsize = 2
        def put_nowait(self, item):
            raise RuntimeError("secret-xyz")
        def get_nowait(self):
            raise queue.Empty
    _put_drop_oldest(Evil(), 1)  # producer never crashes


def test_avatar_publish_garbage_item_and_listener():
    import src.api.avatar_state_api as av
    for item in ({}, {"bot_id": ["secret"], "seq": 1},
                 {"bot_id": "b1"}, "x", None,
                 {"bot_id": "b1", "seq": "x"}):
        av._publish_avatar_change(item)  # never crashes

    # v44: listeners are _AvatarStreamQueue (thread-free); plain
    # queue.Queue is junk and receives nothing by design.
    class EvilQ(av._AvatarStreamQueue):
        def put_nowait(self, ev):
            raise RuntimeError("secret-xyz")
    evil = EvilQ(maxsize=2)
    good = av._AvatarStreamQueue(maxsize=2)
    with av._listeners_lock:
        av._listeners.update({evil, good, "junk"})
        av._listener_visible[id(evil)] = {"b1"}
        av._listener_visible[id(good)] = {"b1"}
    try:
        av._publish_avatar_change({"bot_id": "b1", "seq": 7})
        assert good._items.popleft()["seq"] == 7
        # not visible -> not delivered
        av._publish_avatar_change({"bot_id": "other", "seq": 8})
        assert not good._items
    finally:
        with av._listeners_lock:
            av._listeners.clear()
            av._listener_visible.clear()
