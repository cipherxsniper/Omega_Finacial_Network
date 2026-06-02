from omega_merkle_finality_engine import create_merkle_engine
from omega_ledger_notary import create_notary


class ExternalAuditAPI:
    """
    Read-only regulatory inspection layer
    """

    def __init__(self, ledger_engine):
        self.engine = ledger_engine
        self.notary = create_notary()

    def get_audit_snapshot(self):
        snapshot = self.engine.snapshot()
        return self.notary.sign_snapshot(snapshot)

    def get_replay_state(self):
        return self.engine.replay()

    def get_merkle_root(self):
        return self.engine.root()


def create_audit_api(engine):
    return ExternalAuditAPI(engine)
