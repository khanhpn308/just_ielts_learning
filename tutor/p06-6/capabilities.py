"""P06.6 capability inventory and fail-closed preflight.

This is an offline planning gate, not authentication, permission, evidence
issuance, a transport implementation, or a model-callable tool. Historical
proof is descriptive and never upgrades a live operation. No user data is read.
"""
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType


class Target(str, Enum):
    CHATGPT_PROJECT = "chatgpt-project"
    CODEX_LOCAL = "codex-local"
    CODEX_HOSTED = "codex-hosted"
    ANTIGRAVITY_IDE = "antigravity-ide"
    GEMINI_CHAT = "gemini-chat"
    GEMINI_CLI = "gemini-cli"
    LOCAL_REFERENCE = "local-reference"


class Operation(str, Enum):
    LEGACY_LEARNING = "legacy-learning"
    TRANSPORT_DIAGNOSTIC = "transport-diagnostic"
    AUTHORITATIVE_READ = "authoritative-read"
    INDEPENDENT_ASSESSMENT = "independent-assessment"
    DURABLE_SAVE = "durable-save"
    NATIVE_SETTINGS = "native-settings"
    VERIFIED_RESUME = "verified-resume"


class Status(str, Enum):
    LEGACY_ONLY = "LEGACY_ONLY"
    HISTORICAL_ONLY = "HISTORICAL_ONLY"
    DOCUMENTED_ONLY = "DOCUMENTED_ONLY"
    PROTOTYPE_ONLY = "PROTOTYPE_ONLY"
    BLOCKED = "BLOCKED"


@dataclass(frozen=True)
class Decision:
    status: Status
    reason: str

    @property
    def live_learner_access(self):
        # A later reviewed adapter may implement a separate qualification gate.
        # This baseline deliberately cannot authorize any live access.
        return False


# Evidence from the pinned P02.1B compatibility matrix and P06.5 release report.
_DIAGNOSTIC = MappingProxyType({
    Target.CHATGPT_PROJECT: Decision(Status.HISTORICAL_ONLY, "TRANSPORT_DEMO_ONLY"),
    Target.CODEX_LOCAL: Decision(Status.HISTORICAL_ONLY, "LOOPBACK_READ_PROOF_ONLY"),
    Target.CODEX_HOSTED: Decision(Status.DOCUMENTED_ONLY, "HOSTED_ISSUER_UNQUALIFIED"),
    Target.ANTIGRAVITY_IDE: Decision(Status.DOCUMENTED_ONLY, "CLIENT_NOT_EXERCISED"),
    Target.GEMINI_CHAT: Decision(Status.DOCUMENTED_ONLY, "ACCOUNT_ELIGIBILITY_UNVERIFIED"),
    Target.GEMINI_CLI: Decision(Status.DOCUMENTED_ONLY, "CLIENT_NOT_EXERCISED"),
    Target.LOCAL_REFERENCE: Decision(Status.PROTOTYPE_ONLY, "SYNTHETIC_P06_5_ONLY"),
})
_LEGACY = frozenset({Target.CHATGPT_PROJECT, Target.CODEX_LOCAL})
_HOSTED = frozenset({Target.CHATGPT_PROJECT, Target.CODEX_HOSTED,
                     Target.GEMINI_CHAT})
_REASONS = MappingProxyType({
    Operation.AUTHORITATIVE_READ: "CURRENT_SCOPED_READ_UNVERIFIED",
    Operation.INDEPENDENT_ASSESSMENT: "NATIVE_INGRESS_AND_VISIBILITY_UNVERIFIED",
    Operation.DURABLE_SAVE: "NATIVE_CONFIRMATION_AND_RECEIPTS_UNVERIFIED",
    Operation.NATIVE_SETTINGS: "NATIVE_SETTINGS_AUTHORITY_UNVERIFIED",
    Operation.VERIFIED_RESUME: "CLIENT_RESTART_AND_READBACK_UNVERIFIED",
})


def preflight(target: Target, operation: Operation) -> Decision:
    """Use operator-selected typed inputs; unknown values fail closed.

    Do not call this from a model tool or treat it as a live access grant.
    """
    if not isinstance(target, Target) or not isinstance(operation, Operation):
        return Decision(Status.BLOCKED, "UNKNOWN_TARGET_OR_OPERATION")
    if operation is Operation.TRANSPORT_DIAGNOSTIC:
        return _DIAGNOSTIC[target]
    if operation is Operation.LEGACY_LEARNING:
        if target in _LEGACY:
            return Decision(Status.LEGACY_ONLY, "EXISTING_PRIVATE_WORKFLOW_ONLY")
        return Decision(Status.BLOCKED, "LEGACY_WORKFLOW_NOT_QUALIFIED")
    if target is Target.LOCAL_REFERENCE:
        return Decision(Status.BLOCKED, "SYNTHETIC_REFERENCE_NOT_LIVE_CLIENT")
    if target in _HOSTED:
        return Decision(Status.BLOCKED, "HOSTED_ISSUER_AND_CLIENT_UNQUALIFIED")
    return Decision(Status.BLOCKED, _REASONS[operation])


def inventory():
    """Return a bounded, data-free snapshot for operator diagnostics."""
    return tuple((target.value, operation.value, preflight(target, operation))
                 for target in Target for operation in Operation)


if __name__ == "__main__":
    for target, operation, decision in inventory():
        print(target, operation, decision.status.value, decision.reason, sep="\t")
