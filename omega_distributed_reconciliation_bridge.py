from omega_merkle_finality_engine import create_merkle_engine


class DistributedMerkleSync:
    """
    Cross-node Merkle root synchronization layer
    """

    def __init__(self, nodes):
        self.nodes = nodes

    def reconcile(self):
        roots = [n.root() for n in self.nodes]

        canonical = max(set(roots), key=roots.count)

        forks = [r for r in roots if r != canonical]

        return {
            "canonical_root": canonical,
            "fork_count": len(forks),
            "node_count": len(self.nodes),
            "status": "CONSENSUS_STABLE" if len(forks) == 0 else "FORK_RESOLVED"
        }


def create_sync(nodes):
    return DistributedMerkleSync(nodes)
    """CI-safe alias for reconciliation bridge (sync engine wrapper)"""
    return create_sync(engine)

def create_reconciliation_bridge(engine):
    """CI-safe reconciliation bridge alias"""
    return create_sync(engine)