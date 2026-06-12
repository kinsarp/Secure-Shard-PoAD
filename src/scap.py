from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
from typing import Dict, List, Set, Tuple
import pandas as pd

from .poad import finality_reached, quorum_size


class Status(str, Enum):
    NEW = 'NEW'
    LOCKED = 'LOCKED'
    COMMITTED = 'COMMITTED'
    ABORTED = 'ABORTED'


@dataclass(frozen=True)
class CrossShardTransaction:
    """Transaction tuple used by Section 3.5 and SCAP in Section 4.3."""
    sender: str
    receiver: str
    nonce: int
    source_shard: str
    destination_shards: Tuple[str, ...]
    payload: str = 'asset-transfer'

    @property
    def gid(self) -> str:
        raw = f'{self.sender}|{self.receiver}|{self.nonce}|{self.source_shard}|{self.destination_shards}|{self.payload}'
        return sha256(raw.encode()).hexdigest()[:24]

    @property
    def touched_shards(self) -> Tuple[str, ...]:
        return (self.source_shard, *self.destination_shards)


@dataclass
class ShardState:
    shard_id: str
    validator_count: int
    locked: Dict[str, CrossShardTransaction] = field(default_factory=dict)
    committed: Set[str] = field(default_factory=set)
    aborted: Set[str] = field(default_factory=set)
    nonces: Set[Tuple[str, int]] = field(default_factory=set)

    def can_lock(self, tx: CrossShardTransaction) -> bool:
        if tx.gid in self.locked or tx.gid in self.committed or tx.gid in self.aborted:
            return False
        if (tx.sender, tx.nonce) in self.nonces:
            return False
        return True

    def lock(self, tx: CrossShardTransaction) -> bool:
        if not self.can_lock(tx):
            return False
        self.locked[tx.gid] = tx
        self.nonces.add((tx.sender, tx.nonce))
        return True

    def commit(self, tx: CrossShardTransaction) -> None:
        self.locked.pop(tx.gid, None)
        self.committed.add(tx.gid)

    def rollback(self, tx: CrossShardTransaction) -> None:
        self.locked.pop(tx.gid, None)
        self.aborted.add(tx.gid)


@dataclass
class SCAPResult:
    gid: str
    status: Status
    locked_shards: int
    commit_certificates: int
    rolled_back_shards: int
    reason: str
    trace: List[Dict]


class SCAPProtocol:
    """Algorithm 1 and Algorithm 2 implementation.
    """

    def __init__(self, scap_config: Dict, quorum_fraction: float = 2/3):
        self.config = scap_config
        self.quorum_fraction = quorum_fraction

    def run(self, tx: CrossShardTransaction, shards: Dict[str, ShardState], votes_by_shard: Dict[str, int], timeout: bool = False) -> SCAPResult:
        trace: List[Dict] = []
        touched = tx.touched_shards
        locked: List[str] = []

        # Phase 1: Prepare. Each shard validates nonce/resource availability and locks tentatively.
        for sid in touched:
            shard = shards[sid]
            ok = shard.lock(tx)
            trace.append({'phase': 'PREPARE', 'shard': sid, 'action': 'LOCKED' if ok else 'ABORT', 'gid': tx.gid})
            if ok:
                locked.append(sid)
            else:
                for lid in locked:
                    shards[lid].rollback(tx)
                    trace.append({'phase': 'ROLLBACK', 'shard': lid, 'action': 'RELEASE_LOCK', 'gid': tx.gid})
                return SCAPResult(tx.gid, Status.ABORTED, len(locked), 0, len(locked), 'lock_or_nonce_failure', trace)

        if timeout:
            # Timeout: no partial commit is permitted; all tentative locks are released.
            for lid in locked:
                shards[lid].rollback(tx)
                trace.append({'phase': 'ROLLBACK', 'shard': lid, 'action': 'TIMEOUT_RELEASE', 'gid': tx.gid})
            return SCAPResult(tx.gid, Status.ABORTED, len(locked), 0, len(locked), 'timeout_rollback', trace)

        # Phase 2: Commit certificate collection. Each touched shard requires quorum votes.
        certs = 0
        for sid in touched:
            n = shards[sid].validator_count
            votes = votes_by_shard.get(sid, 0)
            required = quorum_size(n, self.quorum_fraction)
            ok = finality_reached(votes, n, self.quorum_fraction)
            trace.append({'phase': 'CERTIFY', 'shard': sid, 'votes': votes, 'required': required, 'action': 'CERTIFIED' if ok else 'QUORUM_FAILED', 'gid': tx.gid})
            if ok:
                certs += 1
            else:
                for lid in locked:
                    shards[lid].rollback(tx)
                    trace.append({'phase': 'ROLLBACK', 'shard': lid, 'action': 'INSUFFICIENT_QUORUM_RELEASE', 'gid': tx.gid})
                return SCAPResult(tx.gid, Status.ABORTED, len(locked), certs, len(locked), 'insufficient_quorum', trace)

        # Phase 3: Finality acknowledgement. Commit is applied only after all certificates exist.
        for sid in touched:
            shards[sid].commit(tx)
            trace.append({'phase': 'FINALIZE', 'shard': sid, 'action': 'COMMITTED', 'gid': tx.gid})
        return SCAPResult(tx.gid, Status.COMMITTED, len(locked), certs, 0, 'committed', trace)


def example_scap_trace(config: Dict) -> pd.DataFrame:
    shards = {f'S{i}': ShardState(f'S{i}', 25) for i in range(1, 4)}
    tx = CrossShardTransaction('device_A', 'device_B', 1, 'S1', ('S2', 'S3'))
    votes = {'S1': 18, 'S2': 18, 'S3': 18}
    protocol = SCAPProtocol(config['scap'], config['poad_consensus']['quorum_fraction'])
    result = protocol.run(tx, shards, votes)
    return pd.DataFrame(result.trace)
