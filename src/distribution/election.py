"""Leader Election for Jarvis AI OS Distribution — UBX-005 重写。

本文件曾是一个**假**实现：leader 由 ``self._candidates`` 这个实例 dict 的
**插入顺序**裁决（"first contestant wins"），``is_leader()`` 不查 TTL，
``renew_lease()`` 因为先给 ``last_heartbeat`` 赋值再比较而恒返回 ``False``，
``_stop_renewal()`` 是 ``pass``（续租线程永不停止）。

现在是**基于租约**的选主：leader = 当前持有协调层租约的人。

* 谁先拿到租约谁就是 leader；他人拿到即被拒（不再有"两个 leader"）。
* ``is_leader()`` **检查 TTL**：租约过期即自动退位并通知 listener。
* ``renew_lease()`` 真的续租（委托给 :class:`~src.distribution.coordination.
  DistributedLease`）。
* ``_stop_renewal()`` 用 :class:`threading.Event` **真的**停掉线程。
* 过期由后端判定（文件后端用 wall clock，redis 后端用 Redis 侧 TTL），
  与主机 uptime 无关。
* 后端裁决形状先判定（election-check）：``ok="false"`` 不封主、垃圾令牌
  不强转、``validate="false"`` 不保主、release 被拒不报干净退位。
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from src.common.election_value import (
    MAX_CANDIDATES,
    MAX_LISTENERS,
    acquire_verdict_or_none,
    contestant_or_none,
    duration_ms_or_none,
    error_label,
    generation_or_zero,
    judged_candidates,
    lease_interface_or_none,
    renewal_interval_sec,
    stop_event_set,
    task_is_alive,
    token_int_or_none,
    true_flag,
    view_holder_or_none,
    view_state_or_none,
)
from src.common.expiry_value import finite_number_or_none
from src.distribution.coordination import (
    DistributedLease,
    FencingToken,
    get_distributed_lease,
)

logger = logging.getLogger(__name__)

#: 选主使用的租约名（与 executor / lock 租约隔离）。
LEADER_LEASE_NAME = "leader-election"


class LeaderElection:
    """基于租约的领导选举。

    Multiple contestants compete to become the leader by acquiring ONE named
    coordination lease. The winner holds the lease and can perform leader-only
    operations. When the lease expires (or is lost), ``is_leader()`` demotes
    automatically and a new contestant can take over with a strictly greater
    fencing token.
    """

    def __init__(self, lease_duration: int = 10000,
                 renewal_deadline: int = 5000,
                 session_ttl: int = 20000,
                 lease: Optional[DistributedLease] = None) -> None:
        """
        Args:
            lease_duration: leader 租约时长（毫秒）。
            renewal_deadline: 多久续一次（毫秒），应 < lease_duration。
            session_ttl: 兼容旧签名；存活性由租约到期决定，不再单独使用。
            lease: 注入的租约（测试用）。默认取协调层的 ``leader-election``。
        """
        # NaN/inf/negative/bool/string durations would install a
        # never-expiring (or crashing) leader; refuse at construct.
        judged_lease = duration_ms_or_none(lease_duration)
        judged_renewal = duration_ms_or_none(renewal_deadline)
        judged_session = duration_ms_or_none(session_ttl)
        if judged_lease is None or judged_renewal is None \
                or judged_session is None:
            raise ValueError(
                "lease_duration/renewal_deadline/session_ttl must be "
                "positive finite milliseconds")
        self.lease_duration = judged_lease
        self.renewal_deadline = judged_renewal
        self.session_ttl = judged_session

        # Election state
        self._is_leader = False
        self._leader_id: Optional[str] = None
        self._token: Optional[FencingToken] = None
        # Fencing high-water mark: a re-election acquire must mint
        # a strictly greater token, never replay/regress.
        self._last_token: Optional[int] = None
        self._expires_at: float = 0.0
        if lease is None:
            self._lease: DistributedLease = get_distributed_lease(
                LEADER_LEASE_NAME)
        elif lease_interface_or_none(lease) is None:
            # A garbage injected lease crashed on first use; refuse
            # at construct instead of poisoning the election.
            raise ValueError(
                "lease must provide acquire/validate/renew/release")
        else:
            self._lease = lease

        # 仅用于统计展示 —— **不参与**领导裁决。
        self._candidates: Dict[str, Dict[str, Any]] = {}
        self._listeners: List[Callable[[str, bool], None]] = []

        self._stop_event = threading.Event()
        self._renewal_task: Optional[threading.Thread] = None
        self._renewal_generation = 0
        # ci-red6: intentional stop vs failed/died renewal.  The v75
        # heal in is_leader/start_election resurrected an explicitly
        # stopped renewal, so the lease never expired and a leader
        # whose renewal was stopped never demoted.
        self._renewal_stopped = False
        self._lock = threading.RLock()

    # --- 生命周期 ------------------------------------------------------
    @property
    def ttl_sec(self) -> float:
        judged = duration_ms_or_none(self.lease_duration)
        return judged / 1000.0 if judged is not None else 0.0

    def _judged_leader(self) -> Optional[str]:
        """Current leader identity if state shapes are judged."""
        leader = contestant_or_none(self._leader_id)
        if leader is None or token_int_or_none(self._token) is None:
            return None
        if not true_flag(self._is_leader):
            return None
        return leader

    def _locally_expired(self) -> bool:
        judged_expiry = finite_number_or_none(self._expires_at)
        return judged_expiry is None or time.time() >= judged_expiry

    def _record_candidate(self, contestant_id: str) -> None:
        now = time.time()
        self._candidates = judged_candidates(self._candidates, now=now)
        # Prune stale contestants (except the current leader) so the
        # stats table cannot grow without bound.
        window = self.ttl_sec
        if window > 0:
            leader = contestant_or_none(self._leader_id)
            self._candidates = {
                cid: row for cid, row in self._candidates.items()
                if cid == leader or now - row["last_heartbeat"] < window
            }
        if contestant_id not in self._candidates \
                and len(self._candidates) >= MAX_CANDIDATES:
            return
        self._candidates[contestant_id] = {
            "last_heartbeat": now,
            "lease_start": now,
        }

    def start_election(self, contestant_id: str) -> bool:
        """参选。拿到租约即成为 leader，否则返回 ``False``。"""
        judged = contestant_or_none(contestant_id)
        if judged is None:
            raise ValueError("contestant_id must be a non-empty string")
        demoted = None
        with self._lock:
            leader = self._judged_leader()
            if leader is not None and not self._locally_expired():
                # One instance holds one leadership: re-starting as
                # the leader is already-leader (no second renewal
                # thread); another contestant cannot corrupt the
                # leader flag on this instance. Already-leader is
                # only claimed after the backend validates: a lease
                # stolen behind our back must not read True on the
                # stale flag (leader-check).
                self._record_candidate(judged)
                if leader != judged:
                    return False
                try:
                    valid = self._lease.validate(
                        leader,
                        FencingToken(token_int_or_none(self._token)))
                except Exception as exc:  # noqa: BLE001 - fail-closed
                    logger.error(
                        "Lease validate backend failed: %s",
                        error_label(exc))
                    valid = False
                if true_flag(valid):
                    # I/J v75: already-leader must also heal a
                    # renewal thread that failed to start (or
                    # died), never report leader with no renewal.
                    task = self._renewal_task
                    if not self._renewal_stopped and (
                            task is None or not task_is_alive(task)):
                        self._start_renewal()
                    return True
                demoted = leader
                self._is_leader = False
                self._leader_id = None
                self._token = None
                self._stop_renewal(join=False)
            elif self._leader_id is not None or self._token is not None:
                # Stale/garbage leadership state: clear before a
                # fresh acquire so a loss cannot resurrect it.
                self._is_leader = False
                self._leader_id = None
                self._token = None
                self._stop_renewal(join=False)
            self._record_candidate(judged)
            if self.ttl_sec <= 0:
                result = False
            else:
                try:
                    raw_verdict = self._lease.acquire(
                        judged, self.ttl_sec)
                except Exception as exc:  # noqa: BLE001 - fail-closed
                    # Acquire backend failure loses cleanly, never
                    # crashes the election (leader-check).
                    logger.error(
                        "Lease acquire backend failed: %s",
                        error_label(exc))
                    raw_verdict = None
                verdict = acquire_verdict_or_none(raw_verdict)
                last = token_int_or_none(self._last_token)
                if verdict is not None and verdict[0] \
                        and last is not None and verdict[1] <= last:
                    # Fencing replay/regression: a re-election must
                    # mint a strictly greater token or lose cleanly.
                    # The backend lease was still acquired: release
                    # it, or a clean loss keeps blocking every
                    # other contestant until expiry (leader-check-b).
                    try:
                        self._lease.release(
                            judged, FencingToken(verdict[1]))
                    except Exception as exc:  # noqa: BLE001
                        logger.error(
                            "Lease release backend failed: %s",
                            error_label(exc))
                    verdict = None
                if verdict is None or not verdict[0]:
                    # 别人正持有 / 裁决垃圾 —— 明确落选，绝不自封。
                    self._is_leader = False
                    result = False
                else:
                    self._token = FencingToken(verdict[1])
                    self._last_token = verdict[1]
                    self._expires_at = time.time() + self.ttl_sec
                    # A listener may step down re-entrantly during
                    # the become notification; report the state
                    # that actually holds, never a stale True.
                    result = self._become_leader(judged)
        if demoted is not None and not result:
            self._notify(demoted, False)
        return result

    def _notify(self, contestant_id: str, is_leader: bool) -> None:
        listeners = self._listeners if isinstance(
            self._listeners, list) else []
        for listener in list(listeners):
            if not callable(listener):
                continue
            try:
                listener(contestant_id, is_leader)
            except Exception as exc:  # noqa: BLE001 - 坏 listener 不该掀翻选主
                logger.error("Error in election listener: %s",
                             error_label(exc))

    def _become_leader(self, contestant_id: str) -> bool:
        self._is_leader = True
        self._leader_id = contestant_id
        token = token_int_or_none(self._token)
        self._start_renewal()
        self._notify(contestant_id, True)
        still = self._judged_leader() == contestant_id \
            and token_int_or_none(self._token) == token
        if still:
            logger.info("%s is now the leader (token=%s)",
                        contestant_id, self._token)
        return still

    def _demote(self, expected_token: Optional[int] = None) -> None:
        """租约已失 —— 立刻退位并通知 listener（不再谎报 leader）。

        Token-scoped when ``expected_token`` is given: a stale
        demote from an old term must never clear a newer term's
        leader while its backend lease stays held (leader-check-b).
        """
        with self._lock:
            if expected_token is not None and \
                    token_int_or_none(self._token) != expected_token:
                return
            old = contestant_or_none(self._leader_id)
            if old is None and self._token is None \
                    and not true_flag(self._is_leader):
                self._leader_id = None
                return
            self._is_leader = False
            self._leader_id = None
            self._token = None
        self._stop_renewal()
        if old is not None:
            self._notify(old, False)
            logger.info("%s lost leadership (lease expired or superseded)", old)

    def renew_lease(self, contestant_id: str) -> bool:
        """真的续租。旧实现恒返回 ``False``（先赋值后比较），这里修掉了。"""
        judged = contestant_or_none(contestant_id)
        if judged is None:
            return False
        demote = False
        current = None
        with self._lock:
            # The candidate table is stats-only and never gates
            # renewal: a garbage/missing row used to kill renewal
            # silently (thread exits, flag stays leader, no
            # notify). Leadership + backend decide (leader-check).
            self._record_candidate(judged)
            if self._judged_leader() != judged or self.ttl_sec <= 0:
                return False
            current = token_int_or_none(self._token)
            if self._locally_expired():
                # Expired term demotes like is_leader/current_token;
                # renew must not resurrect it on the same token
                # (leader-check-b).
                demote = True
            else:
                try:
                    new = self._lease.renew(
                        judged, FencingToken(current), self.ttl_sec)
                except Exception as exc:  # noqa: BLE001 - 后端故障 fail-closed 退位
                    logger.error("Lease renewal backend failed: %s",
                                 error_label(exc))
                    demote = True
                else:
                    judged_token = token_int_or_none(new)
                    if judged_token is None or judged_token < current:
                        # 续不动 / 裁决垃圾 / 令牌回退 => 租约已被夺走、
                        # 已过期或后端围栏倒退，退位不续命。
                        demote = True
                    else:
                        self._token = FencingToken(judged_token)
                        self._last_token = judged_token
                        self._expires_at = time.time() + self.ttl_sec
                        return True
        if demote:
            self._demote(expected_token=current)
        return False

    def step_down(self, contestant_id: str) -> bool:
        """主动退位：释放租约，让他人可以立刻接管（拿到更大的令牌）。

        Only a real release reports a clean step-down; a refused or
        failed release keeps leadership (still the holder, retryable)
        instead of lying while the lease stays held.
        """
        judged = contestant_or_none(contestant_id)
        if judged is None:
            return False
        with self._lock:
            if self._judged_leader() != judged:
                return False
            token = FencingToken(token_int_or_none(self._token))
        # Pause renewal first so it cannot renew under the release;
        # a failed release restarts it (still the holder).
        self._stop_renewal(join=False)
        try:
            released = self._lease.release(judged, token)
        except Exception as exc:  # noqa: BLE001 - 释放失败如实报 False
            logger.error("Lease release backend failed: %s",
                         error_label(exc))
            released = False
        if not true_flag(released):
            with self._lock:
                if self._judged_leader() == judged:
                    self._start_renewal()
            return False
        with self._lock:
            if contestant_or_none(self._leader_id) != judged:
                return True  # already demoted/superseded meanwhile
            self._is_leader = False
            self._leader_id = None
            self._token = None
        self._stop_renewal()
        self._notify(judged, False)
        logger.info("%s stepped down as leader", judged)
        return True

    def is_leader(self, contestant_id: Optional[str] = None) -> bool:
        """是否是当前 leader —— **检查 TTL**。

        旧实现只读一个布尔位，租约过期后仍自称 leader（脑裂的教科书成因）。
        这里：本地到期时间或后端判定任一不成立即退位并返回 ``False``。
        """
        if contestant_id is not None:
            judged = contestant_or_none(contestant_id)
            if judged is None:
                return False
        else:
            judged = None
        expected_token = None
        with self._lock:
            leader = self._judged_leader()
            expected_token = token_int_or_none(self._token)
            if leader is None:
                if self._leader_id is not None or self._token is not None \
                        or true_flag(self._is_leader):
                    pass  # garbage/stale state: demote below
                else:
                    return False
            elif judged is not None and judged != leader:
                return False
            elif not self._locally_expired():
                try:
                    valid = self._lease.validate(
                        leader,
                        FencingToken(token_int_or_none(self._token)))
                except Exception as exc:  # noqa: BLE001 - 后端故障 fail-closed
                    logger.error(
                        "Lease validate backend failed: %s",
                        error_label(exc))
                    valid = False
                if true_flag(valid):
                    # I/J v75: already-leader must also heal a
                    # renewal thread that failed to start (or
                    # died), never report leader with no renewal.
                    task = self._renewal_task
                    if not self._renewal_stopped and (
                            task is None or not task_is_alive(task)):
                        self._start_renewal()
                    return True
        # 退位必须**在锁外**做：_demote() 会停续租线程，而那个线程可能正等着
        # 这把锁——在锁内 join 会自锁。Token-scoped: a newer term
        # that took over meanwhile is never cleared by this stale
        # check (leader-check-b).
        self._demote(expected_token=expected_token)
        return False

    def current_token(self) -> Optional[FencingToken]:
        """当前 leader 的围栏令牌（用于证明接管后令牌严格变大）。

        Only a live leader has a current token: an expired or
        demoted instance must not keep presenting its old token
        as current fencing authority (leader-check).
        """
        leader = self._judged_leader()
        if leader is None or self._locally_expired():
            return None
        judged = token_int_or_none(self._token)
        if judged is None:
            return None
        try:
            valid = self._lease.validate(leader, FencingToken(judged))
        except Exception as exc:  # noqa: BLE001 - fail-closed
            logger.error("Lease validate backend failed: %s",
                         error_label(exc))
            valid = False
        if not true_flag(valid):
            # Stolen behind our back: never present the old token
            # as current fencing authority.
            self._demote(expected_token=judged)
            return None
        return FencingToken(judged)

    # --- listeners ------------------------------------------------------
    def add_listener(self, listener: Callable[[str, bool], None]) -> None:
        if not callable(listener):
            raise ValueError("listener must be callable")
        if not isinstance(self._listeners, list):
            self._listeners = []
        if any(existing is listener for existing in self._listeners):
            return
        if len(self._listeners) >= MAX_LISTENERS:
            raise ValueError("too many election listeners")
        self._listeners.append(listener)

    def remove_listener(self, listener: Callable[[str, bool], None]) -> None:
        if not isinstance(self._listeners, list):
            self._listeners = []
            return
        self._listeners = [
            existing for existing in self._listeners
            if existing is not listener
        ]

    # --- 续租线程 --------------------------------------------------------
    def _start_renewal(self) -> None:
        self._renewal_stopped = False
        # Generation + per-generation event: a superseded renewal
        # thread exits instead of renewing alongside its successor.
        # Tampered generation/event state reads judged, never crashes.
        stop_event_set(self._stop_event)
        generation = generation_or_zero(self._renewal_generation) + 1
        self._renewal_generation = generation
        stop_event = threading.Event()
        self._stop_event = stop_event

        def renewal_loop() -> None:
            interval = renewal_interval_sec(
                self.renewal_deadline, self.lease_duration)
            while not stop_event.wait(interval):
                if generation != generation_or_zero(
                        self._renewal_generation):
                    break
                try:
                    leader = contestant_or_none(self._leader_id)
                    if leader is None:
                        break
                    if not self.renew_lease(leader):
                        break  # 续不动 = 已失主，线程退出（不空转）
                except Exception as exc:  # noqa: BLE001
                    logger.error("Lease renewal failed: %s",
                                 error_label(exc))
                    break

        task = threading.Thread(
            target=renewal_loop, name="leader-lease-renewal", daemon=True
        )
        try:
            task.start()
        except Exception as exc:  # noqa: BLE001 - spawn refusal
            # I/J v75: a failed start left _renewal_task pointing
            # at a dead thread and raised through _become_leader
            # after the leader flag was set (no notify, no
            # renewal).  Clear it and log; the lease itself is
            # still truly held, and the already-leader path
            # retries the spawn.
            self._renewal_task = None
            logger.error(
                "Lease renewal thread failed to start: %s",
                error_label(exc))
            return
        self._renewal_task = task

    def _stop_renewal(self, join: bool = True) -> None:
        """真的停掉续租线程。旧实现是 ``pass``（线程泄漏）。"""
        self._renewal_stopped = True
        self._renewal_generation = \
            generation_or_zero(self._renewal_generation) + 1
        stop_event_set(self._stop_event)
        task = self._renewal_task
        self._renewal_task = None
        if join and task is not None and task_is_alive(task) \
                and task is not threading.current_thread():
            # 有界 join：即使续租线程此刻正等着 _lock 也不会把调用方永久卡死。
            # Tampered join state never crashes demote/step-down.
            try:
                joiner = getattr(task, "join", None)
            except Exception:  # noqa: BLE001
                joiner = None
            if callable(joiner):
                try:
                    joiner(timeout=1.0)
                except Exception as exc:  # noqa: BLE001
                    logger.error("Renewal join failed: %s",
                                 error_label(exc))

    # --- 观测 ------------------------------------------------------------
    def get_stats(self) -> Dict[str, Any]:
        # Real leadership (expiry + backend validate), never the
        # stale flag; garbage view/rows read as None/skipped.
        leader_now = self.is_leader()
        try:
            view = self._lease.current()
        except Exception as exc:  # noqa: BLE001 - 观测面不崩、不编造
            logger.error("Lease current backend failed: %s",
                         error_label(exc))
            view = None
        with self._lock:
            now = time.time()
            candidates = judged_candidates(self._candidates, now=now)
            self._candidates = candidates
            window = self.ttl_sec
            return {
                "is_leader": leader_now,
                "leader_id": contestant_or_none(self._leader_id)
                if leader_now else None,
                "token": token_int_or_none(self._token)
                if leader_now else None,
                "contestant_count": len(candidates),
                "active_contestants": len([
                    row for row in candidates.values()
                    if window > 0
                    and 0 <= now - row["last_heartbeat"] < window
                ]),
                "lease_holder": view_holder_or_none(view),
                "lease_state": view_state_or_none(view),
            }


# Module-level convenience
_default_election: Optional[LeaderElection] = None
_default_election_guard = threading.Lock()


def get_leader_election(lease_duration: int = 10000,
                        renewal_deadline: int = 5000,
                        session_ttl: int = 20000,
                        lease: Optional[DistributedLease] = None) -> LeaderElection:
    """Get the default Leader Election instance.

    An existing singleton is returned only for a compatible call:
    garbage durations are refused instead of silently ignored, a
    different injected lease is refused instead of silently
    keeping the first one, and different valid durations are
    refused instead of silently keeping the first timing
    (leader-check).
    """
    global _default_election

    judged_lease = duration_ms_or_none(lease_duration)
    judged_renewal = duration_ms_or_none(renewal_deadline)
    judged_session = duration_ms_or_none(session_ttl)
    if judged_lease is None or judged_renewal is None \
            or judged_session is None:
        raise ValueError(
            "lease_duration/renewal_deadline/session_ttl must be "
            "positive finite milliseconds")
    if lease is not None and lease_interface_or_none(lease) is None:
        raise ValueError("lease must provide acquire/validate/renew/release")

    with _default_election_guard:
        if _default_election is None:
            _default_election = LeaderElection(
                lease_duration=lease_duration,
                renewal_deadline=renewal_deadline,
                session_ttl=session_ttl,
                lease=lease,
            )
        elif not isinstance(_default_election, LeaderElection):
            # Tampered singleton: refuse neutrally, never crash and
            # never silently fork a second default election.
            raise ValueError("default leader election state is invalid")
        elif lease is not None and lease is not _default_election._lease:
            raise ValueError(
                "default leader election already bound to another lease")
        elif (duration_ms_or_none(_default_election.lease_duration)
                != judged_lease
                or duration_ms_or_none(_default_election.renewal_deadline)
                != judged_renewal
                or duration_ms_or_none(_default_election.session_ttl)
                != judged_session):
            raise ValueError(
                "default leader election already bound to other durations")
        return _default_election


def start_election(contestant_id: str) -> bool:
    """Convenience function to start an election."""
    election = get_leader_election()
    return election.start_election(contestant_id)


def is_leader(contestant_id: str) -> bool:
    """Convenience function to check if a contestant is the leader."""
    election = get_leader_election()
    return election.is_leader(contestant_id)


def renew_lease(contestant_id: str) -> bool:
    """Convenience function to renew a leader lease."""
    election = get_leader_election()
    return election.renew_lease(contestant_id)
