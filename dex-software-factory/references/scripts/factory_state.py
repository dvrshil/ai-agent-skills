#!/usr/bin/env python3
"""Initialize and validate durable software-factory workflow state."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence


STATE_FILENAME = "factory-state.json"
SCHEMA_VERSION = 4

# Fast work deliberately has no factory-state lifecycle. If it needs durable
# state, approval provenance, or restartability, it is Standard work.
LANES = ("standard", "full", "incident")
ACTIVE_MODES = ("normal", "incident")
RELEASE_STATES = (
    "not-in-scope",
    "planning",
    "unmitigated",
    "contained",
    "local-candidate",
    "release-candidate",
    "staged",
    "deployed",
    "production-observed",
)
REQUESTED_RELEASE_BOUNDARIES = (
    "undetermined",
    "not-in-scope",
    "contained",
    "local-candidate",
    "release-candidate",
    "staged",
    "deployed",
    "production-observed",
)
PHASE_NAMES = (
    "product",
    "architecture",
    "program_design",
    "slice_plan",
    "execution",
    "release",
)
PHASE_DEPENDENCIES = {
    "product": [],
    "architecture": ["product"],
    "program_design": ["architecture"],
    "slice_plan": ["program_design"],
    "execution": ["slice_plan"],
    "release": ["execution"],
}
PHASE_ARTIFACTS = {
    "product": "01-product.md",
    "architecture": "02-architecture.md",
    "program_design": "03-program-design.md",
    "slice_plan": "04-slices.md",
    "execution": "evidence/",
    "release": "05-release.md",
}

OPERATIONAL_SUCCESS_VALUES = {
    "queue_replay": {"replayed", "deduplicated", "skipped-idempotent"},
    "migration": {"migrated", "already-migrated", "verified-no-change"},
    "data_reconciliation": {"matched", "corrected", "compensated"},
    "money_reconciliation": {"matched", "compensated", "refunded", "reversed"},
}

ALLOWED_PHASE_STATUSES = {
    "not-needed",
    "pending",
    "researching",
    "proposed",
    "approved",
    "implementing",
    "blocked",
    "invalidated",
    "verified",
    "complete",
}
ALLOWED_SLICE_STATUSES = {
    "pending",
    "implementing",
    "review-pending",
    "blocked",
    "invalidated",
    "verified",
    "complete",
}
DEPENDENCY_SATISFIED_STATUSES = {"not-needed", "approved", "verified", "complete"}
DEPENDENCY_ENFORCED_STATUSES = {"approved", "implementing", "verified", "complete"}
PHASE_APPROVAL_REQUIRED_STATUSES = {
    "approved",
    "implementing",
    "verified",
    "complete",
}
ACTIVE_OR_TERMINAL_STATUSES = {
    "approved",
    "implementing",
    "verified",
    "complete",
}
NEXT_PHASE_STATUSES = {
    "pending",
    "researching",
    "proposed",
    "implementing",
    "blocked",
    "invalidated",
}

REVIEWER_KINDS = {
    "accountable-human",
    "specialist-human",
    "independent-agent",
    "controller",
}
REVIEW_TYPES = {"spec", "engineering", "security", "maintainability", "release"}
REVIEW_REQUIRED_FIELDS = (
    "Reviewer",
    "Reviewer kind",
    "Reviewer relationship",
    "Reviewed at",
    "Review type",
    "Scope",
    "Candidate/base/head",
    "Requirements/decision versions",
    "Evidence inspected",
    "Files/diff inspected",
    "Human diff review required before",
    "Human attestation evidence",
    "Spec compliance",
    "Engineering quality",
    "Release readiness",
    "Critical findings",
    "Blocking findings",
    "Unresolved findings",
)

REVIEWER_RELATIONSHIPS = {"non-implementer", "implementer", "controller"}
REVIEW_VERDICTS = {
    "Spec compliance": {"pass", "fail", "cannot verify"},
    "Engineering quality": {"pass", "fail", "cannot verify"},
    "Release readiness": {"pass", "fail", "not in scope"},
}
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
ISO_UTC_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
INCIDENT_ARTIFACT_PATTERN = re.compile(
    r"^investigations/incident-\d{8}T\d{6}Z\.md$"
)
EVIDENCE_LEVELS = {"E0", "E1", "E2", "E3", "E4"}
EVIDENCE_REQUIRED_FIELDS = (
    "Candidate",
    "Evidence level",
    "Observed at",
    "Command or source",
    "Outcome",
)
E4_REQUIRED_FIELDS = (
    "Environment",
    "Deployment",
    "Configuration",
    "Canary or rollout",
    "Action at",
    "Observation window",
    "Operator",
)
EVIDENCE_COMMON_DETAIL_FIELDS = (
    "Expected signal",
    "Result detail",
    "Supports",
    "Does not establish",
    "Freshness invalidated by",
)
E2_DETAIL_FIELDS = (
    "RED or baseline",
    "Focused checks",
    "Integration or contract checks",
    "Observable demonstration",
    "Affected regression checks",
)
E3_DETAIL_FIELDS = (
    "Full required checks",
    "Migration or compatibility",
    "Security or failure modes",
    "Rollout rehearsal",
    "Rollback rehearsal",
)
OPERATIONAL_OBLIGATION_NAMES = (
    "queue_replay",
    "migration",
    "data_reconciliation",
    "money_reconciliation",
)
OPERATIONAL_OBLIGATION_STATUSES = {
    "undetermined",
    "not-applicable",
    "planned",
    "blocked",
    "complete",
}
FINDING_SEVERITIES = {"Critical", "Important", "Minor", "Question"}
FINDING_STATUSES = {
    "open",
    "fixed",
    "rejected-with-rationale",
    "deferred-with-owner",
    "blocking",
}
UNRESOLVED_FINDING_STATUSES = {"open", "deferred-with-owner", "blocking"}
NON_CONCRETE_VALUES = {
    "pending",
    "unknown",
    "tbd",
    "todo",
    "n/a",
    "na",
    "none",
    "not available",
    "not-applicable",
    "not applicable",
    "unavailable",
    "unverified",
    "not verified",
    "not observed",
}
ALLOWED_HISTORY_EVENTS = {
    "workflow_initialized",
    "phase_status_changed",
    "slice_status_changed",
    "scope_invalidated",
    "scope_revalidated",
    "blocker_added",
    "blocker_resolved",
    "release_state_changed",
    "mode_changed",
    "approval_recorded",
    "evidence_recorded",
    "review_recorded",
}

PHASE_STATUS_TRANSITIONS = {
    "not-needed": {"pending", "researching", "invalidated", "blocked"},
    "pending": {"not-needed", "researching", "proposed", "blocked", "invalidated"},
    "researching": {"not-needed", "proposed", "blocked", "invalidated"},
    "proposed": {"researching", "approved", "blocked", "invalidated"},
    "approved": {"implementing", "verified", "complete", "blocked", "invalidated"},
    "implementing": {"verified", "complete", "blocked", "invalidated"},
    "blocked": {
        "pending",
        "researching",
        "proposed",
        "approved",
        "implementing",
        "verified",
        "complete",
        "invalidated",
    },
    "invalidated": {"researching", "proposed", "approved", "blocked"},
    "verified": {"implementing", "complete", "blocked", "invalidated"},
    "complete": {"blocked", "invalidated"},
}
SLICE_STATUS_TRANSITIONS = {
    "pending": {"implementing", "blocked", "invalidated"},
    "implementing": {"review-pending", "verified", "blocked", "invalidated"},
    "review-pending": {"implementing", "verified", "complete", "blocked", "invalidated"},
    "blocked": {
        "pending",
        "implementing",
        "review-pending",
        "verified",
        "complete",
        "invalidated",
    },
    "invalidated": {"pending", "implementing", "blocked"},
    "verified": {"implementing", "complete", "blocked", "invalidated"},
    "complete": {"blocked", "invalidated"},
}
RELEASE_STATE_TRANSITIONS = {
    "not-in-scope": {"planning", "unmitigated"},
    "planning": {"not-in-scope", "unmitigated", "contained", "local-candidate", "release-candidate"},
    "unmitigated": {"contained", "planning"},
    "contained": {"unmitigated", "local-candidate", "release-candidate", "deployed"},
    "local-candidate": {"planning", "contained", "release-candidate"},
    "release-candidate": {"planning", "contained", "local-candidate", "staged", "deployed"},
    "staged": {"contained", "release-candidate", "deployed"},
    "deployed": {"contained", "release-candidate", "production-observed"},
    "production-observed": {"contained", "planning"},
}

HANDOFF_REQUIRED_FIELDS = (
    "Updated at",
    "Controller",
    "Route and current phase/slice",
    "Requested outcome and non-goals",
    "Approval envelope/version",
    "Approved artifact versions",
    "Candidate/base/head",
    "Branch/workspace",
    "Release state",
    "Initial dirty-state manifest",
    "Agent-owned delta",
    "Completed/active/invalidated/blocked work",
    "Active workers and handoff paths",
    "Evidence and reviews",
    "Risks and blockers",
    "External resources/processes and owners",
    "Rollback/cleanup state",
    "Exact next action and prerequisites",
    "Stop conditions still active",
)

PHASE_REQUIRED_SECTIONS = {
    "product": {
        "User and problem",
        "Outcome and success evidence",
        "Journey and states",
        "Acceptance criteria",
        "Product semantics requiring approval",
        "Non-goals",
        "Mockups",
        "Open feasibility questions",
    },
    "architecture": {
        "Current-state evidence",
        "Proposed system fit",
        "End-to-end flow",
        "Contracts",
        "Data and invariants",
        "Trust boundaries",
        "Reliability and operations",
        "Rollout and rollback",
        "Alternatives and least-confident decisions",
    },
    "program_design": {
        "File-tree diff",
        "Call-stack changes",
        "Types and signatures",
        "State transitions and invariants",
        "Error and observability map",
        "Test design",
        "Maintainability review",
        "Least-confident decisions",
    },
    "release": {
        "Release state",
        "Preconditions",
        "Rollout",
        "Rollback and containment",
        "Operator checklist",
        "Production evidence",
    },
}

# Structural markers from the artifact templates. These do not pretend to
# judge whether a design is good; they ensure a Full packet exposes the
# task-specific contracts a human must actually review instead of accepting
# generic filler under the right headings.
PHASE_CONTENT_REQUIREMENTS = {
    "product": (
        (r"(?im)^-\s*Desired outcome:\s*\S+", "a Desired outcome field"),
        (r"(?im)^-\s*Measure:\s*\S+", "a Measure field"),
        (r"(?ims)^-\s*Given\s+.+?\bwhen\b.+?\bthen\b", "a Given/when/then acceptance criterion"),
        (r"(?im)^##\s+Non-goals\s*$", "an explicit Non-goals section"),
    ),
    "architecture": (
        (r"(?im)^-\s*Ownership:\s*\S+", "an Ownership field"),
        (r"(?im)^-\s*Consistency/ordering/idempotency:\s*\S+", "a consistency/idempotency contract"),
        (r"(?i)\b(?:authorization|tenancy|trust boundary)\b", "an authorization or tenancy trust-boundary statement"),
        (r"(?i)\b(?:timeouts?|retries|cancellation|degradation)\b", "a reliability failure-mode statement"),
        (r"(?i)\brollback\b", "a rollback contract"),
    ),
    "program_design": (
        (r"(?s)```diff\s+.+?```", "a diff-form file-tree or call-stack contract"),
        (r"(?i)\b(?:signature|type|result|error)\b", "a type/signature contract"),
        (r"(?i)\b(?:invariant|forbidden transition|atomicity)\b", "an invariant or atomicity contract"),
        (r"(?i)\btest\b.+?\bbehavior\b", "a behavior-oriented test contract"),
        (r"(?i)\bmaintainability\b", "a maintainability assessment"),
    ),
    "release": (
        (r"(?im)^-\s*Current:\s*\S+", "a Current release-state field"),
        (r"(?im)^-\s*Observation window:\s*\S+", "an Observation window field"),
        (r"(?im)^-\s*Abort thresholds?:\s*\S+", "an Abort threshold field"),
        (r"(?im)^-\s*Stop new effects:\s*\S+", "a containment action"),
        (r"(?im)^-\s*\[[ xX]\]\s+\S+", "an executable operator checklist item"),
    ),
}
STANDARD_PLAN_REQUIRED_SECTIONS = {"Product", "Architecture", "Program design", "Slices"}
INCIDENT_REQUIRED_SECTIONS = {
    "Identity and authority",
    "Impact and invariant",
    "Preserved evidence",
    "Containment decision",
    "Timebox and no-go gate",
    "Proof boundary and next route",
}
BRIEF_REQUIRED_SECTIONS = {
    "Outcome and scope",
    "Agent may proceed autonomously with",
    "Human/operator decision is required for",
    "Review cadence",
    "Stop conditions",
    "Environment boundary",
}
INCIDENT_MITIGATION_REQUIRED_FIELDS = (
    "Harm stopped or invariant restored",
    "Exact scope and non-goals",
    "Candidate/base identity",
    "Files/configuration/resources changed",
    "Reproduction and RED evidence",
    "Mitigation and GREEN evidence",
    "Regression/security/failure evidence",
    "Queue, migration, data, or external-effect safety proof",
    "Review verdict and accountable reviewer",
    "Rollout steps, owner, signals, observation window, abort threshold",
    "Rollback/containment and compensating actions",
    "Residual risk and structural debt",
    "Operator handoff and next decision",
)

DEFAULT_APPROVAL_ENVELOPE = {
    "version": 1,
    "approval_id": None,
    "autonomous_actions": ["read-only research", "focused verification"],
    "human_decisions": [
        "unresolved product semantics",
        "irreversible or externally consequential actions",
    ],
    "stop_conditions": [
        "user-owned change overlap",
        "security or privacy uncertainty",
        "invalidated approved decision",
        "production enablement",
        "missing evidence required for the requested claim",
    ],
    "review_cadence": "at each load-bearing slice and before release readiness",
    "retry_budget": 3,
    "review_loop_budget": 2,
    "environment_boundary": {
        "local": {
            "authorized": True,
            "scope": "read-only research and focused verification",
        },
        "test_sandbox": {"authorized": False, "scope": "not authorized"},
        "staging": {"authorized": False, "scope": "not authorized"},
        "production": {"authorized": False, "scope": "not authorized"},
    },
    "expires_when": [
        "an approved decision is invalidated",
        "the environment changes materially",
        "the user revokes or replaces the envelope",
    ],
}


def current_utc_time() -> datetime:
    """Return the current UTC time; kept separate so deadline tests can inject a clock."""

    return datetime.now(timezone.utc).replace(microsecond=0)


def utc_now() -> str:
    """Return a stable UTC timestamp suitable for state records."""

    return current_utc_time().isoformat().replace("+00:00", "Z")


def parse_utc_timestamp(value: Any) -> datetime | None:
    """Parse the schema's second-resolution UTC timestamp format."""

    if not isinstance(value, str) or not ISO_UTC_PATTERN.fullmatch(value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except ValueError:
        return None


def is_concrete_value(value: Any) -> bool:
    """Reject empty, placeholder, and explicitly unresolved control values."""

    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.strip().lower()
    return not re.search(r"<[^>]+>", value) and normalized not in NON_CONCRETE_VALUES


def parse_observation_window(value: Any) -> tuple[datetime, datetime] | None:
    """Parse the machine-checkable `start=<UTC>; end=<UTC>` E4 interval."""

    if not isinstance(value, str):
        return None
    components: dict[str, str] = {}
    for component in value.split(";"):
        key, separator, raw_value = component.strip().partition("=")
        if not separator or key not in {"start", "end"} or key in components:
            return None
        components[key] = raw_value.strip()
    if set(components) != {"start", "end"}:
        return None
    start = parse_utc_timestamp(components["start"])
    end = parse_utc_timestamp(components["end"])
    if start is None or end is None or end <= start:
        return None
    return start, end


def normalize_artifact_version(value: Any) -> str | None:
    """Normalize approval `vN` and artifact header `N` to one semantic identity."""

    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"v?(\d+)", value.strip(), flags=re.IGNORECASE)
    if match is None or int(match.group(1)) <= 0:
        return None
    return str(int(match.group(1)))


def canonical_sha256(value: Any) -> str:
    """Hash a JSON value using a stable representation."""

    payload = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def approval_envelope_sha256(envelope: dict[str, Any]) -> str:
    """Hash approval-relevant envelope fields without its circular approval id."""

    approval_basis = copy.deepcopy(envelope)
    approval_basis.pop("approval_id", None)
    return canonical_sha256(approval_basis)


def approval_scope_sha256(scope: Sequence[str]) -> str:
    """Bind an approval's exact normalized authority scope immutably."""

    return canonical_sha256(sorted(scope))


def file_sha256(path: Path) -> str:
    """Return a streaming SHA-256 digest for an artifact."""

    digest = hashlib.sha256()
    with path.open("rb") as artifact:
        for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fsync_directory(directory: Path) -> None:
    """Persist directory-entry changes where the platform supports it."""

    descriptor = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def slugify(value: str) -> str:
    """Convert a human feature name into a conservative filesystem slug."""

    normalized = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return normalized or "feature"


def initial_phase_statuses(lane: str) -> dict[str, str]:
    """Return safe initial phase statuses for a workflow lane."""

    if lane == "incident":
        return {
            "product": "not-needed",
            "architecture": "researching",
            "program_design": "not-needed",
            "slice_plan": "not-needed",
            "execution": "pending",
            "release": "pending",
        }
    return {phase_name: "pending" for phase_name in PHASE_NAMES}


def initial_release_state(lane: str) -> str:
    """Return the most conservative truthful release state for a new workflow."""

    if lane == "incident":
        return "unmitigated"
    return "planning"


def initial_requested_release_state(lane: str) -> str:
    """Return the request boundary that must be made explicit before execution."""

    return "contained" if lane == "incident" else "undetermined"


def initial_not_needed_reason(lane: str, phase_name: str) -> str | None:
    """Explain every route-level phase omission instead of silently skipping it."""

    if lane != "incident":
        return None
    reasons = {
        "product": "Immediate containment starts from observed harm and an invariant; product design moves to the durable-fix workflow.",
        "program_design": "The bounded mitigation contract replaces a normal program-design phase during containment.",
        "slice_plan": "The single mitigation artifact replaces a normal slice-plan phase during containment.",
    }
    return reasons.get(phase_name)


def compact_utc_timestamp(timestamp: str) -> str:
    """Convert the generated ISO timestamp into a portable filename token."""

    return timestamp.replace("-", "").replace(":", "")


def initial_phase_artifacts(lane: str, timestamp: str) -> dict[str, str]:
    """Return lane-appropriate canonical artifact locations."""

    artifacts = dict(PHASE_ARTIFACTS)
    if lane == "standard":
        for phase_name in (
            "product",
            "architecture",
            "program_design",
            "slice_plan",
        ):
            artifacts[phase_name] = "combined-plan.md"
        artifacts["execution"] = "slices/"
    elif lane == "incident":
        incident_artifact = (
            f"investigations/incident-{compact_utc_timestamp(timestamp)}.md"
        )
        artifacts.update(
            {
                "product": "00-brief.md",
                "architecture": incident_artifact,
                "program_design": "slices/mitigation.md",
                "slice_plan": "slices/mitigation.md",
                "execution": "slices/mitigation.md",
                "release": "05-release.md",
            }
        )
    return artifacts


def build_initial_state(feature_name: str, lane: str, slug: str) -> dict[str, Any]:
    """Build a new in-memory state document without writing it."""

    if lane not in LANES:
        raise ValueError(f"Unknown lane {lane!r}; expected one of {', '.join(LANES)}")

    timestamp = utc_now()
    statuses = initial_phase_statuses(lane)
    artifacts = initial_phase_artifacts(lane, timestamp)
    phases = {
        phase_name: {
            "status": statuses[phase_name],
            "depends_on": PHASE_DEPENDENCIES[phase_name],
            "artifact": artifacts[phase_name],
            "not_needed_reason": initial_not_needed_reason(lane, phase_name),
            "approval_id": None,
            "candidate_id": None,
            "evidence": [],
            "review_ids": [],
        }
        for phase_name in PHASE_NAMES
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "feature_name": feature_name,
        "slug": slug,
        "lane": lane,
        "active_mode": "incident" if lane == "incident" else "normal",
        "release_state": initial_release_state(lane),
        "requested_release_state": initial_requested_release_state(lane),
        "candidate_lineage": {
            "candidate": None,
            "base": None,
            "head": None,
        },
        "incident_record": (
            artifacts["architecture"] if lane == "incident" else None
        ),
        "created_at": timestamp,
        "updated_at": timestamp,
        "approval_envelope": copy.deepcopy(DEFAULT_APPROVAL_ENVELOPE),
        "phases": phases,
        "approvals": {},
        "slices": [],
        "active_blockers": [],
        "operational_obligations": {
            name: {
                "status": "undetermined",
                "rationale": "Not yet assessed against the approved architecture and release scope.",
                "ledger_paths": [],
            }
            for name in OPERATIONAL_OBLIGATION_NAMES
        },
        "break_glass": None,
        "history": [
            {
                "at": timestamp,
                "event": "workflow_initialized",
                "detail": f"Initialized {lane} lane.",
            }
        ],
    }


def write_state(state_path: Path, state: dict[str, Any]) -> None:
    """Publish a new state file atomically without following or replacing links."""

    parent = state_path.parent
    if not parent.is_dir() or parent.is_symlink():
        raise ValueError(f"Workflow directory must be a real directory: {parent}")
    if os.path.lexists(state_path):
        raise FileExistsError(f"State already exists: {state_path}")

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".factory-state.", suffix=".tmp", dir=parent
    )
    temporary_path = Path(temporary_name)
    published = False
    try:
        payload = json.dumps(state, indent=2, sort_keys=False) + "\n"
        with os.fdopen(descriptor, "w", encoding="utf-8") as temporary_file:
            descriptor = -1
            temporary_file.write(payload)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        try:
            os.link(temporary_path, state_path, follow_symlinks=False)
        except FileExistsError as error:
            raise FileExistsError(f"State already exists: {state_path}") from error
        published = True
        fsync_directory(parent)
    except Exception:
        if published:
            try:
                state_path.unlink()
                fsync_directory(parent)
                published = False
            except OSError:
                pass
        raise
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary_path.unlink()
        except FileNotFoundError:
            pass
        if published:
            try:
                fsync_directory(parent)
            except OSError:
                # The state link was already fsynced; failure to persist removal of the
                # private temporary name must not turn a successful create into a false failure.
                pass


def initialize_state(plan_directory: Path, feature_name: str, lane: str) -> Path:
    """Create a workflow state document without overwriting existing state."""

    if lane not in LANES:
        raise ValueError(f"Unknown lane {lane!r}; expected one of {', '.join(LANES)}")
    plan_directory = Path(plan_directory)
    requested_path = plan_directory.absolute()
    macos_system_aliases = {
        Path("/var"): Path("/private/var"),
        Path("/tmp"): Path("/private/tmp"),
        Path("/etc"): Path("/private/etc"),
    }
    current = Path(requested_path.anchor)
    for component in requested_path.parts[1:]:
        current = current / component
        if os.path.lexists(current) and current.is_symlink():
            expected_target = macos_system_aliases.get(current)
            if expected_target is not None and current.resolve() == expected_target:
                continue
            raise ValueError(
                f"Workflow path must not traverse a symlink component: {current}"
            )
    plan_directory.mkdir(parents=True, exist_ok=True)
    if plan_directory.is_symlink() or not plan_directory.is_dir():
        raise ValueError(
            f"Workflow directory must be a real directory: {plan_directory}"
        )
    state_path = plan_directory / STATE_FILENAME
    if os.path.lexists(state_path):
        raise FileExistsError(f"State already exists: {state_path}")

    state = build_initial_state(feature_name, lane, slugify(feature_name))
    created_directories: list[Path] = []
    try:
        for directory_name in ("evidence", "reviews", "slices", "investigations"):
            directory = plan_directory / directory_name
            if os.path.lexists(directory):
                if directory.is_symlink() or not directory.is_dir():
                    raise ValueError(
                        f"Required workflow directory is not a real directory: {directory}"
                    )
                continue
            directory.mkdir()
            created_directories.append(directory)
        write_state(state_path, state)
    except Exception:
        if not os.path.lexists(state_path):
            for directory in reversed(created_directories):
                try:
                    directory.rmdir()
                except OSError:
                    pass
        raise
    return state_path


def resolve_state_path(path: Path) -> Path:
    """Accept either a workflow directory or its state file."""

    return path / STATE_FILENAME if path.is_dir() else path


def read_state(path: Path) -> dict[str, Any]:
    """Read JSON state and require an object at the document root."""

    state_path = resolve_state_path(path)
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"State file not found: {state_path}") from error
    except OSError as error:
        raise ValueError(f"Unable to read state file {state_path}: {error}") from error
    except json.JSONDecodeError as error:
        raise ValueError(
            "State file is not valid JSON at "
            f"line {error.lineno}, column {error.colno}: {state_path}"
        ) from error

    if not isinstance(payload, dict):
        raise ValueError(f"State root must be a JSON object: {state_path}")
    return payload


def require_non_empty_string(
    state: dict[str, Any], key: str, errors: list[str]
) -> None:
    value = state.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{key}: must be a non-empty string")


def validate_approval_envelope(state: dict[str, Any], errors: list[str]) -> None:
    envelope = state.get("approval_envelope")
    if not isinstance(envelope, dict):
        errors.append("approval_envelope: must be an object")
        return

    version = envelope.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version <= 0:
        errors.append("approval_envelope.version: must be a positive integer")

    approval_id = envelope.get("approval_id")
    if approval_id is not None and (
        not isinstance(approval_id, str) or not approval_id.strip()
    ):
        errors.append("approval_envelope.approval_id: must be a string or null")

    for key in ("autonomous_actions", "human_decisions", "stop_conditions"):
        values = envelope.get(key)
        if not isinstance(values, list) or not all(
            isinstance(value, str) and value.strip() for value in values
        ):
            errors.append(f"approval_envelope.{key}: must be a list of non-empty strings")
    review_cadence = envelope.get("review_cadence")
    if not isinstance(review_cadence, str) or not review_cadence.strip():
        errors.append("approval_envelope.review_cadence: must be a non-empty string")

    for key in ("retry_budget", "review_loop_budget"):
        value = envelope.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            errors.append(f"approval_envelope.{key}: must be a positive integer")

    environment_boundary = envelope.get("environment_boundary")
    environment_names = ("local", "test_sandbox", "staging", "production")
    if not isinstance(environment_boundary, dict):
        errors.append(
            "approval_envelope.environment_boundary: must be an object"
        )
    else:
        for environment_name in environment_names:
            boundary = environment_boundary.get(environment_name)
            prefix = f"approval_envelope.environment_boundary.{environment_name}"
            if not isinstance(boundary, dict):
                errors.append(f"{prefix}: must be an object")
                continue
            if not isinstance(boundary.get("authorized"), bool):
                errors.append(f"{prefix}.authorized: must be a boolean")
            scope = boundary.get("scope")
            if not isinstance(scope, str) or not scope.strip():
                errors.append(f"{prefix}.scope: must be a non-empty string")

    expires_when = envelope.get("expires_when")
    if not isinstance(expires_when, list) or not expires_when or not all(
        isinstance(value, str) and value.strip() for value in expires_when
    ):
        errors.append(
            "approval_envelope.expires_when: must be a non-empty list of non-empty strings"
        )


def validate_candidate_lineage(state: dict[str, Any], errors: list[str]) -> None:
    """Validate the integrated candidate/base/head identity used by release reviews."""

    lineage = state.get("candidate_lineage")
    if not isinstance(lineage, dict):
        errors.append("candidate_lineage: must be an object")
        return
    for key in ("candidate", "base", "head"):
        value = lineage.get(key)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            errors.append(f"candidate_lineage.{key}: must be a non-empty string or null")

    if state.get("release_state") not in {
        "release-candidate",
        "staged",
        "deployed",
        "production-observed",
    }:
        return
    for key in ("candidate", "base", "head"):
        if not is_concrete_value(lineage.get(key)):
            errors.append(
                f"candidate_lineage.{key}: release claims require an exact concrete identity"
            )

    phases = state.get("phases")
    if not isinstance(phases, dict):
        return
    for phase_name in ("execution", "release"):
        phase = phases.get(phase_name)
        if (
            isinstance(phase, dict)
            and is_concrete_value(lineage.get("candidate"))
            and phase.get("candidate_id") != lineage.get("candidate")
        ):
            errors.append(
                f"candidate_lineage.candidate: must exactly match phases.{phase_name}.candidate_id"
            )


def validate_state_timestamps(state: dict[str, Any], errors: list[str]) -> None:
    """Keep state, history, and approval time moving forward rather than backdating proof."""

    created_at = parse_utc_timestamp(state.get("created_at"))
    updated_at = parse_utc_timestamp(state.get("updated_at"))
    if created_at is None:
        errors.append("created_at: must be an ISO UTC timestamp")
    if updated_at is None:
        errors.append("updated_at: must be an ISO UTC timestamp")
    if created_at is not None and updated_at is not None and updated_at < created_at:
        errors.append("updated_at: must not precede created_at")

    history = state.get("history")
    if updated_at is not None and isinstance(history, list):
        latest_history = max(
            (
                timestamp
                for event in history
                if isinstance(event, dict)
                and (timestamp := parse_utc_timestamp(event.get("at"))) is not None
            ),
            default=None,
        )
        if latest_history is not None and updated_at < latest_history:
            errors.append("updated_at: must be at or after the latest history event")


def validate_requested_release_state(state: dict[str, Any], errors: list[str]) -> None:
    """Bind completion claims to the boundary the workflow was asked to reach."""

    requested = state.get("requested_release_state")
    if requested not in REQUESTED_RELEASE_BOUNDARIES:
        errors.append(
            "requested_release_state: expected one of "
            + ", ".join(REQUESTED_RELEASE_BOUNDARIES)
        )
        return
    phases = state.get("phases")
    if not isinstance(phases, dict):
        return
    progressed = any(
        isinstance(phase, dict)
        and phase.get("status") in ACTIVE_OR_TERMINAL_STATUSES
        for phase in phases.values()
    )
    if progressed and requested == "undetermined":
        errors.append(
            "requested_release_state: must be selected before approved or implementing work"
        )

    release = phases.get("release")
    if not isinstance(release, dict) or release.get("status") != "complete":
        return
    current = state.get("release_state")
    boundary_rank = {
        "not-in-scope": 0,
        "contained": 1,
        "local-candidate": 2,
        "release-candidate": 3,
        "staged": 4,
        "deployed": 5,
        "production-observed": 6,
    }
    if requested == "undetermined":
        return
    if requested == "contained":
        satisfied = current in {
            "contained",
            "local-candidate",
            "release-candidate",
            "staged",
            "deployed",
            "production-observed",
        }
    elif requested == "not-in-scope":
        satisfied = current == "not-in-scope"
    else:
        satisfied = (
            current in boundary_rank
            and boundary_rank[current] >= boundary_rank[requested]
        )
    if not satisfied:
        errors.append(
            "phases.release.status: cannot be complete before requested release boundary "
            f"{requested!r}; current release_state is {current!r}"
        )


def validate_operational_obligations(state: dict[str, Any], errors: list[str]) -> None:
    """Require explicit disposition of queue, migration, data, and money duties."""

    obligations = state.get("operational_obligations")
    if not isinstance(obligations, dict):
        errors.append("operational_obligations: must be an object")
        return
    for name in OPERATIONAL_OBLIGATION_NAMES:
        prefix = f"operational_obligations.{name}"
        obligation = obligations.get(name)
        if not isinstance(obligation, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        status = obligation.get("status")
        if status not in OPERATIONAL_OBLIGATION_STATUSES:
            errors.append(
                f"{prefix}.status: expected one of "
                f"{', '.join(sorted(OPERATIONAL_OBLIGATION_STATUSES))}"
            )
        if not is_concrete_value(obligation.get("rationale")):
            errors.append(f"{prefix}.rationale: must be a concrete non-placeholder string")
        ledger_paths = obligation.get("ledger_paths")
        if not isinstance(ledger_paths, list) or not all(
            isinstance(path, str) and path.strip() for path in ledger_paths
        ):
            errors.append(f"{prefix}.ledger_paths: must be a list of non-empty strings")
            ledger_paths = []
        if status == "complete" and not ledger_paths:
            errors.append(f"{prefix}.ledger_paths: complete obligations require a ledger")
        if status == "not-applicable" and ledger_paths:
            errors.append(f"{prefix}.ledger_paths: not-applicable obligations cannot name ledgers")

    claim_state = state.get("release_state")
    phases = state.get("phases")
    execution_complete = bool(
        isinstance(phases, dict)
        and isinstance(phases.get("execution"), dict)
        and phases["execution"].get("status") == "complete"
    )
    if claim_state in {"release-candidate", "staged", "deployed", "production-observed"} or execution_complete:
        for name in OPERATIONAL_OBLIGATION_NAMES:
            obligation = obligations.get(name)
            if isinstance(obligation, dict) and obligation.get("status") not in {
                "not-applicable",
                "complete",
            }:
                errors.append(
                    f"operational_obligations.{name}.status: {claim_state!r} requires "
                    "complete or explicitly not-applicable disposition"
                )
    elif claim_state == "contained":
        for name in OPERATIONAL_OBLIGATION_NAMES:
            obligation = obligations.get(name)
            if isinstance(obligation, dict) and obligation.get("status") in {
                "undetermined",
                "planned",
            }:
                errors.append(
                    f"operational_obligations.{name}.status: contained incidents require "
                    "not-applicable, blocked, or complete disposition"
                )


def validate_incident_record(state: dict[str, Any], errors: list[str]) -> None:
    """Require an explicit linked incident record for standalone and overlay modes."""

    incident_record = state.get("incident_record")
    if state.get("active_mode") == "incident":
        if not isinstance(incident_record, str) or not INCIDENT_ARTIFACT_PATTERN.fullmatch(
            incident_record
        ):
            errors.append(
                "incident_record: Incident mode requires "
                "investigations/incident-<UTC timestamp>.md"
            )
        if state.get("release_state") == "planning":
            errors.append(
                "release_state: Incident mode must state unmitigated, contained, or a concrete candidate/release boundary"
            )
    elif incident_record is not None and (
        not isinstance(incident_record, str)
        or not INCIDENT_ARTIFACT_PATTERN.fullmatch(incident_record)
    ):
        errors.append("incident_record: must be a timestamped incident path or null")


def validate_approvals(state: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    approvals = state.get("approvals")
    if not isinstance(approvals, dict):
        errors.append("approvals: must be an object")
        return {}

    for approval_id, approval in approvals.items():
        prefix = f"approvals.{approval_id}"
        if not isinstance(approval_id, str) or not approval_id.strip():
            errors.append("approvals: every approval id must be a non-empty string")
        if not isinstance(approval, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        scope = approval.get("scope")
        if not isinstance(scope, list) or not scope or not all(
            isinstance(value, str) and value.strip() for value in scope
        ):
            errors.append(f"{prefix}.scope: must be a non-empty list of non-empty strings")
        elif len(scope) != len(set(scope)):
            errors.append(f"{prefix}.scope: duplicate scope ids are not allowed")
        scope_digest = approval.get("scope_sha256")
        if not isinstance(scope_digest, str) or not SHA256_PATTERN.fullmatch(
            scope_digest
        ):
            errors.append(f"{prefix}.scope_sha256: must be a lowercase SHA-256")
        elif isinstance(scope, list) and all(
            isinstance(value, str) and value.strip() for value in scope
        ) and scope_digest != approval_scope_sha256(scope):
            errors.append(f"{prefix}.scope_sha256: must bind the exact approval scope")
        for key in ("approved_by", "approved_at", "evidence"):
            value = approval.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}.{key}: must be a non-empty string")
        if parse_utc_timestamp(approval.get("approved_at")) is None:
            errors.append(f"{prefix}.approved_at: must be an ISO UTC timestamp")

        envelope_version = approval.get("envelope_version")
        if (
            isinstance(envelope_version, bool)
            or not isinstance(envelope_version, int)
            or envelope_version <= 0
        ):
            errors.append(f"{prefix}.envelope_version: must be a positive integer")
        envelope_digest = approval.get("envelope_sha256")
        if not isinstance(envelope_digest, str) or not SHA256_PATTERN.fullmatch(
            envelope_digest
        ):
            errors.append(f"{prefix}.envelope_sha256: must be a lowercase SHA-256")

        artifacts = approval.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            errors.append(
                f"{prefix}.artifacts: must be a non-empty immutable artifact-binding list"
            )
            continue
        seen_paths: set[str] = set()
        for artifact_index, artifact in enumerate(artifacts):
            artifact_prefix = f"{prefix}.artifacts[{artifact_index}]"
            if not isinstance(artifact, dict):
                errors.append(f"{artifact_prefix}: must be an object")
                continue
            for key in ("path", "version"):
                value = artifact.get(key)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{artifact_prefix}.{key}: must be a non-empty string")
            if normalize_artifact_version(artifact.get("version")) is None:
                errors.append(
                    f"{artifact_prefix}.version: must be a positive semantic version such as v1"
                )
            digest = artifact.get("sha256")
            if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
                errors.append(f"{artifact_prefix}.sha256: must be a lowercase SHA-256")
            path = artifact.get("path")
            if isinstance(path, str) and path:
                if path in seen_paths:
                    errors.append(f"{artifact_prefix}.path: duplicate artifact path {path!r}")
                seen_paths.add(path)
    return approvals


def validate_envelope_approval(
    state: dict[str, Any], approvals: dict[str, Any], errors: list[str]
) -> None:
    """Tie workflow progress to an explicitly approved envelope version."""

    envelope = state.get("approval_envelope")
    if not isinstance(envelope, dict):
        return

    phases = state.get("phases")
    slices = state.get("slices")
    requires_approval = False
    if isinstance(phases, dict):
        requires_approval = any(
            isinstance(phase, dict)
            and phase.get("status") in ACTIVE_OR_TERMINAL_STATUSES
            for phase in phases.values()
        )
    if not requires_approval and isinstance(slices, list):
        requires_approval = any(
            isinstance(slice_state, dict)
            and slice_state.get("status")
            in {"implementing", "review-pending", "verified", "complete"}
            for slice_state in slices
        )

    approval_id = envelope.get("approval_id")
    if requires_approval and not approval_id:
        errors.append(
            "approval_envelope.approval_id: workflow progress requires an approved envelope"
        )
        return
    if not isinstance(approval_id, str) or not approval_id:
        return

    approval = approvals.get(approval_id)
    if approval_id not in approvals:
        errors.append(
            f"approval_envelope.approval_id: {approval_id!r} is not present in approvals"
        )
        return
    if not isinstance(approval, dict):
        errors.append(
            f"approval_envelope.approval_id: {approval_id!r} is not a valid approval record"
        )
        return
    scope = approval.get("scope", [])
    if isinstance(scope, list) and "approval_envelope" not in scope:
        errors.append(
            "approval_envelope.approval_id: "
            f"approval {approval_id!r} does not include approval_envelope"
        )
    current_version = envelope.get("version")
    if approval.get("envelope_version") != current_version:
        errors.append(
            f"approval_envelope.approval_id: approval {approval_id!r} is bound to "
            f"envelope version {approval.get('envelope_version')!r}, not {current_version!r}"
        )
    expected_digest = approval_envelope_sha256(envelope)
    if approval.get("envelope_sha256") != expected_digest:
        errors.append(
            f"approval_envelope.approval_id: approval {approval_id!r} does not match "
            "the current approval envelope content"
        )
    history = state.get("history")
    latest_invalidation = max(
        (
            timestamp
            for event in (history if isinstance(history, list) else [])
            if isinstance(event, dict)
            and event.get("event") == "scope_invalidated"
            and (timestamp := parse_utc_timestamp(event.get("at"))) is not None
        ),
        default=None,
    )
    approved_at = parse_utc_timestamp(approval.get("approved_at"))
    if (
        latest_invalidation is not None
        and (approved_at is None or approved_at <= latest_invalidation)
    ):
        errors.append(
            "approval_envelope.approval_id: decision invalidation expires the envelope; "
            "record a current envelope approval issued after the invalidation"
        )


def validate_referenced_approval_binding(
    state: dict[str, Any],
    approval_id: str,
    approval: dict[str, Any],
    prefix: str,
    errors: list[str],
    *,
    required_artifact: str | None = None,
) -> None:
    """Require a referenced approval to bind the current envelope and artifact."""

    envelope = state.get("approval_envelope")
    if isinstance(envelope, dict):
        if approval.get("envelope_version") != envelope.get("version"):
            errors.append(
                f"{prefix}: approval {approval_id!r} is stale for the current envelope version"
            )
        if approval.get("envelope_sha256") != approval_envelope_sha256(envelope):
            errors.append(
                f"{prefix}: approval {approval_id!r} is stale for the current envelope content"
            )

    artifacts = approval.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        errors.append(
            f"{prefix}: approval {approval_id!r} must bind at least one versioned artifact"
        )
        return
    if required_artifact is None:
        return
    bound_paths = {
        artifact.get("path")
        for artifact in artifacts
        if isinstance(artifact, dict) and isinstance(artifact.get("path"), str)
    }
    if required_artifact not in bound_paths:
        errors.append(
            f"{prefix}: approval {approval_id!r} does not bind current artifact "
            f"{required_artifact!r}"
        )


def validate_phases(
    state: dict[str, Any], approvals: dict[str, Any], errors: list[str]
) -> None:
    phases = state.get("phases")
    if not isinstance(phases, dict):
        errors.append("phases: must be an object")
        return

    missing_phases = [phase_name for phase_name in PHASE_NAMES if phase_name not in phases]
    for phase_name in missing_phases:
        errors.append(f"phases.{phase_name}: missing required phase")

    for phase_name in PHASE_NAMES:
        phase = phases.get(phase_name)
        if not isinstance(phase, dict):
            continue

        prefix = f"phases.{phase_name}"
        status = phase.get("status")
        if status not in ALLOWED_PHASE_STATUSES:
            errors.append(f"{prefix}.status: unknown status {status!r}")
            continue

        not_needed_reason = phase.get("not_needed_reason")
        if status == "not-needed" and not is_concrete_value(not_needed_reason):
            errors.append(
                f"{prefix}.not_needed_reason: not-needed phases require a concrete reason"
            )
        elif status != "not-needed" and not_needed_reason is not None and (
            not isinstance(not_needed_reason, str) or not not_needed_reason.strip()
        ):
            errors.append(f"{prefix}.not_needed_reason: must be a string or null")
        if (
            state.get("lane") == "full"
            and phase_name in {"architecture", "program_design", "slice_plan"}
            and status == "not-needed"
        ):
            errors.append(
                f"{prefix}.status: Full work cannot omit Architecture, Program Design, or Slice Plan"
            )

        dependencies = phase.get("depends_on")
        expected_dependencies = PHASE_DEPENDENCIES[phase_name]
        if dependencies != expected_dependencies:
            errors.append(
                f"{prefix}.depends_on: expected {expected_dependencies!r}"
            )
            dependencies = expected_dependencies

        artifact = phase.get("artifact")
        if not isinstance(artifact, str) or not artifact.strip():
            errors.append(f"{prefix}.artifact: must be a non-empty string")

        approval_id = phase.get("approval_id")
        if approval_id is not None and (
            not isinstance(approval_id, str) or not approval_id.strip()
        ):
            errors.append(f"{prefix}.approval_id: must be a string or null")
        if status in PHASE_APPROVAL_REQUIRED_STATUSES and not approval_id:
            errors.append(
                f"{prefix}.approval_id: {status} phases require an approval"
            )
        if isinstance(approval_id, str) and approval_id:
            if approval_id not in approvals:
                errors.append(
                    f"{prefix}.approval_id: {approval_id!r} is not present in approvals"
                )
            elif not isinstance(approvals[approval_id], dict):
                errors.append(
                    f"{prefix}.approval_id: {approval_id!r} is not a valid approval record"
                )
            else:
                scope = approvals[approval_id].get("scope", [])
                if isinstance(scope, list) and phase_name not in scope:
                    errors.append(
                        f"{prefix}.approval_id: approval {approval_id!r} "
                        "does not include this phase"
                    )
                required_artifact = (
                    artifact
                    if phase_name
                    in {"product", "architecture", "program_design", "slice_plan", "release"}
                    and isinstance(artifact, str)
                    and artifact
                    and status in PHASE_APPROVAL_REQUIRED_STATUSES
                    else None
                )
                validate_referenced_approval_binding(
                    state,
                    approval_id,
                    approvals[approval_id],
                    f"{prefix}.approval_id",
                    errors,
                    required_artifact=required_artifact,
                )

        candidate_id = phase.get("candidate_id")
        if candidate_id is not None and (
            not isinstance(candidate_id, str) or not candidate_id.strip()
        ):
            errors.append(f"{prefix}.candidate_id: must be a string or null")

        evidence = phase.get("evidence")
        if not isinstance(evidence, list) or not all(
            isinstance(item, str) and item.strip() for item in evidence
        ):
            errors.append(f"{prefix}.evidence: must be a list of non-empty strings")
            evidence = []

        review_ids = phase.get("review_ids")
        if not isinstance(review_ids, list) or not all(
            isinstance(item, str) and item.strip() for item in review_ids
        ):
            errors.append(f"{prefix}.review_ids: must be a list of non-empty strings")
            review_ids = []

        if phase_name in {"execution", "release"} and status in {
            "verified",
            "complete",
        }:
            if not candidate_id:
                errors.append(
                    f"{prefix}.candidate_id: {status} {phase_name} requires a candidate identity"
                )
            if not evidence:
                errors.append(f"{prefix}.evidence: {status} {phase_name} requires evidence")
        if phase_name in {"execution", "release"} and status == "complete" and not review_ids:
            errors.append(f"{prefix}.review_ids: complete {phase_name} requires a review")

        if status not in DEPENDENCY_ENFORCED_STATUSES:
            continue
        for dependency_name in dependencies:
            dependency = phases.get(dependency_name)
            if not isinstance(dependency, dict):
                continue
            dependency_status = dependency.get("status")
            dependency_satisfied = dependency_status in DEPENDENCY_SATISFIED_STATUSES
            if phase_name == "release":
                if status == "implementing":
                    dependency_satisfied = dependency_status in {"verified", "complete"}
                elif status == "verified":
                    dependency_satisfied = dependency_status in {"verified", "complete"}
                elif status == "complete":
                    dependency_satisfied = dependency_status == "complete"
            if not dependency_satisfied:
                errors.append(
                    f"{prefix}.status: cannot be {status!r} while dependency "
                    f"{dependency_name!r} is {dependency_status!r}"
                )


def validate_slices(
    state: dict[str, Any], approvals: dict[str, Any], errors: list[str]
) -> None:
    slices = state.get("slices")
    if not isinstance(slices, list):
        errors.append("slices: must be a list")
        return

    envelope = state.get("approval_envelope")
    review_cadence = (
        str(envelope.get("review_cadence", "")).lower()
        if isinstance(envelope, dict)
        else ""
    )
    review_each_slice = "every slice" in review_cadence or "each slice" in review_cadence
    open_review_batch = [
        slice_state
        for slice_state in slices
        if isinstance(slice_state, dict)
        and slice_state.get("status") in {"implementing", "review-pending"}
    ]
    if len(open_review_batch) > 3:
        errors.append(
            "slices: at most three slices may be implementing or review-pending "
            "before a review closes the batch"
        )
    if review_each_slice and len(open_review_batch) > 1:
        errors.append(
            "slices: the approval envelope requires review after each slice; "
            "only one slice may be implementing or review-pending"
        )

    known_slice_ids: set[str] = set()
    prior_slice_statuses: dict[str, Any] = {}
    for index, slice_state in enumerate(slices):
        prefix = f"slices[{index}]"
        if not isinstance(slice_state, dict):
            errors.append(f"{prefix}: must be an object")
            continue

        slice_id = slice_state.get("id")
        if not isinstance(slice_id, str) or not slice_id.strip():
            errors.append(f"{prefix}.id: must be a non-empty string")
        elif slice_id in known_slice_ids:
            errors.append(f"{prefix}.id: duplicate slice id {slice_id!r}")
        else:
            known_slice_ids.add(slice_id)

        name = slice_state.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{prefix}.name: must be a non-empty string")

        status = slice_state.get("status")
        if status not in ALLOWED_SLICE_STATUSES:
            errors.append(f"{prefix}.status: unknown status {status!r}")

        artifact = slice_state.get("artifact")
        if not isinstance(artifact, str) or not artifact.strip():
            errors.append(f"{prefix}.artifact: must be a non-empty string")

        approval_id = slice_state.get("approval_id")
        if approval_id is not None and (
            not isinstance(approval_id, str) or not approval_id.strip()
        ):
            errors.append(f"{prefix}.approval_id: must be a string or null")
        active_statuses = {"implementing", "review-pending", "verified", "complete"}
        if status in active_statuses and not approval_id:
            errors.append(f"{prefix}.approval_id: active slices require an approval")
        elif isinstance(approval_id, str) and approval_id:
            approval = approvals.get(approval_id)
            if approval_id not in approvals:
                errors.append(
                    f"{prefix}.approval_id: {approval_id!r} is not present in approvals"
                )
            elif not isinstance(approval, dict):
                errors.append(
                    f"{prefix}.approval_id: {approval_id!r} is not a valid approval record"
                )
            else:
                scope = approval.get("scope", [])
                accepted_scopes = {"slice_plan", "execution"}
                if isinstance(slice_id, str) and slice_id:
                    accepted_scopes.add(slice_id)
                if isinstance(scope, list) and not accepted_scopes.intersection(scope):
                    errors.append(
                        f"{prefix}.approval_id: approval {approval_id!r} does not cover this slice"
                    )
                validate_referenced_approval_binding(
                    state,
                    approval_id,
                    approval,
                    f"{prefix}.approval_id",
                    errors,
                )

        candidate_id = slice_state.get("candidate_id")
        if candidate_id is not None and (
            not isinstance(candidate_id, str) or not candidate_id.strip()
        ):
            errors.append(f"{prefix}.candidate_id: must be a string or null")
        if status in {"review-pending", "verified", "complete"} and not candidate_id:
            errors.append(
                f"{prefix}.candidate_id: {status} slices require a candidate identity"
            )

        dependencies = slice_state.get("depends_on")
        if not isinstance(dependencies, list) or not all(
            isinstance(dependency, str) for dependency in dependencies
        ):
            errors.append(f"{prefix}.depends_on: must be a list of slice ids")
        else:
            for dependency in dependencies:
                if dependency not in prior_slice_statuses:
                    errors.append(
                        f"{prefix}.depends_on: dependency {dependency!r} must name an earlier slice"
                    )
                    continue
                dependency_status = prior_slice_statuses[dependency]
                dependency_satisfied = dependency_status in {
                    "review-pending",
                    "verified",
                    "complete",
                }
                if review_each_slice:
                    dependency_satisfied = dependency_status in {"verified", "complete"}
                if (
                    status in {"implementing", "review-pending", "verified", "complete"}
                    and not dependency_satisfied
                ):
                    errors.append(
                        f"{prefix}.status: cannot be {status!r} while dependency "
                        f"{dependency!r} is {dependency_status!r}"
                    )

        evidence = slice_state.get("evidence")
        if not isinstance(evidence, list) or not all(
            isinstance(item, str) and item.strip() for item in evidence
        ):
            errors.append(f"{prefix}.evidence: must be a list of non-empty strings")
        elif status in {"review-pending", "verified", "complete"} and not evidence:
            errors.append(f"{prefix}.evidence: {status} slices require evidence")

        review_ids = slice_state.get("review_ids")
        if not isinstance(review_ids, list) or not all(
            isinstance(item, str) and item.strip() for item in review_ids
        ):
            errors.append(f"{prefix}.review_ids: must be a list of non-empty strings")
        elif status == "complete" and not review_ids:
            errors.append(f"{prefix}.review_ids: complete slices require a review")

        if (
            isinstance(slice_id, str)
            and slice_id.strip()
            and slice_id not in prior_slice_statuses
        ):
            prior_slice_statuses[slice_id] = status


def validate_execution_consistency(state: dict[str, Any], errors: list[str]) -> None:
    """Require execution phase claims to be backed by completed slice records."""

    phases = state.get("phases")
    slices = state.get("slices")
    if not isinstance(phases, dict) or not isinstance(slices, list):
        return

    execution = phases.get("execution")
    if not isinstance(execution, dict):
        return

    execution_status = execution.get("status")
    if execution_status not in {"verified", "complete"}:
        return

    if not slices:
        errors.append(
            f"phases.execution.status: {execution_status!r} requires at least one slice"
        )
        return

    slice_statuses = [
        slice_state.get("status") if isinstance(slice_state, dict) else None
        for slice_state in slices
    ]
    required_statuses = (
        {"complete"} if execution_status == "complete" else {"verified", "complete"}
    )
    if any(status not in required_statuses for status in slice_statuses):
        requirement = (
            "every slice to be complete"
            if execution_status == "complete"
            else "every slice to be verified or complete"
        )
        errors.append(
            f"phases.execution.status: {execution_status!r} requires {requirement}"
        )


def validate_active_blockers(state: dict[str, Any], errors: list[str]) -> None:
    blockers = state.get("active_blockers")
    if not isinstance(blockers, list):
        errors.append("active_blockers: must be a list")
        return

    known_ids: set[str] = set()
    for index, blocker in enumerate(blockers):
        prefix = f"active_blockers[{index}]"
        if not isinstance(blocker, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        blocker_id = blocker.get("id")
        if not isinstance(blocker_id, str) or not blocker_id.strip():
            errors.append(f"{prefix}.id: must be a non-empty string")
        elif blocker_id in known_ids:
            errors.append(f"{prefix}.id: duplicate blocker id {blocker_id!r}")
        else:
            known_ids.add(blocker_id)
        scope = blocker.get("scope")
        if not isinstance(scope, list) or not scope or not all(
            isinstance(item, str) and item.strip() for item in scope
        ):
            errors.append(
                f"{prefix}.scope: must be a non-empty list of non-empty strings"
            )
        for key in ("reason", "owner", "blocked_at", "resume_when"):
            value = blocker.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}.{key}: must be a non-empty string")


def validate_blocker_consistency(state: dict[str, Any], errors: list[str]) -> None:
    """Correlate blocked and terminal scopes with the active blocker ledger."""

    blockers = state.get("active_blockers")
    phases = state.get("phases")
    slices = state.get("slices")
    if not isinstance(blockers, list):
        return

    blocker_scopes: list[tuple[str, set[str]]] = []
    for blocker in blockers:
        if not isinstance(blocker, dict):
            continue
        blocker_id = blocker.get("id")
        scope = blocker.get("scope")
        if not isinstance(blocker_id, str) or not isinstance(scope, list):
            continue
        blocker_scopes.append(
            (blocker_id, {item for item in scope if isinstance(item, str)})
        )

    if isinstance(phases, dict):
        for phase_name in PHASE_NAMES:
            phase = phases.get(phase_name)
            if not isinstance(phase, dict):
                continue
            status = phase.get("status")
            covering = [
                blocker_id
                for blocker_id, scope in blocker_scopes
                if phase_name in scope
            ]
            if status == "blocked" and not covering:
                errors.append(
                    f"phases.{phase_name}.status: blocked phases require an active "
                    f"blocker scoped to {phase_name!r}"
                )
            if status in ACTIVE_OR_TERMINAL_STATUSES and covering:
                errors.append(
                    f"phases.{phase_name}.status: cannot be {status!r} while active "
                    f"blocker {covering[0]!r} covers this scope"
                )

    if isinstance(slices, list):
        for index, slice_state in enumerate(slices):
            if not isinstance(slice_state, dict):
                continue
            slice_id = slice_state.get("id")
            if not isinstance(slice_id, str):
                continue
            status = slice_state.get("status")
            covering = [
                blocker_id
                for blocker_id, scope in blocker_scopes
                if slice_id in scope
            ]
            if status == "blocked" and not covering:
                errors.append(
                    f"slices[{index}].status: blocked slices require an active "
                    f"blocker scoped to {slice_id!r}"
                )
            if status in {"implementing", "review-pending", "verified", "complete"} and covering:
                errors.append(
                    f"slices[{index}].status: cannot be {status!r} while active "
                    f"blocker {covering[0]!r} covers this scope"
                )


def approval_covers_revalidated_scope(
    state: dict[str, Any], scope_id: str, approval_id: str
) -> bool:
    """Return whether a current approval explicitly covers a revalidated scope."""

    approvals = state.get("approvals")
    if not isinstance(approvals, dict):
        return False
    approval = approvals.get(approval_id)
    if not isinstance(approval, dict) or not isinstance(approval.get("scope"), list):
        return False
    approval_scope = set(approval["scope"])

    phases = state.get("phases")
    if scope_id in PHASE_NAMES and isinstance(phases, dict):
        phase = phases.get(scope_id)
        return bool(
            isinstance(phase, dict)
            and phase.get("approval_id") == approval_id
            and scope_id in approval_scope
        )

    slices = state.get("slices")
    if isinstance(slices, list):
        for slice_state in slices:
            if not isinstance(slice_state, dict) or slice_state.get("id") != scope_id:
                continue
            return bool(
                slice_state.get("approval_id") == approval_id
                and approval_scope.intersection({scope_id, "slice_plan", "execution"})
            )
    return False


def approval_scope_covers_id(approval: dict[str, Any], scope_id: str) -> bool:
    """Return whether one immutable approval record covers a phase or slice id."""

    scope = approval.get("scope")
    if not isinstance(scope, list):
        return False
    approval_scope = set(scope)
    if scope_id in PHASE_NAMES:
        return scope_id in approval_scope
    return bool(approval_scope.intersection({scope_id, "slice_plan", "execution"}))


def current_approval_ids(state: dict[str, Any]) -> set[str]:
    """Collect approvals that are live bindings, excluding append-only history."""

    identifiers: set[str] = set()
    envelope = state.get("approval_envelope")
    if isinstance(envelope, dict) and isinstance(envelope.get("approval_id"), str):
        identifiers.add(envelope["approval_id"])
    phases = state.get("phases")
    if isinstance(phases, dict):
        for phase in phases.values():
            if isinstance(phase, dict) and isinstance(phase.get("approval_id"), str):
                identifiers.add(phase["approval_id"])
    slices = state.get("slices")
    if isinstance(slices, list):
        for slice_state in slices:
            if isinstance(slice_state, dict) and isinstance(
                slice_state.get("approval_id"), str
            ):
                identifiers.add(slice_state["approval_id"])
    return identifiers


def invalidation_affected_scopes(
    state: dict[str, Any], event: dict[str, Any]
) -> set[str]:
    """Expand an invalidation through phase dependencies and current slices."""

    raw_scope = event.get("scope")
    if not isinstance(raw_scope, list):
        return set()
    affected = {scope_id for scope_id in raw_scope if isinstance(scope_id, str)}
    queue = [scope_id for scope_id in affected if scope_id in PHASE_NAMES]
    while queue:
        current = queue.pop()
        for phase_name, dependencies in PHASE_DEPENDENCIES.items():
            if current in dependencies and phase_name not in affected:
                affected.add(phase_name)
                queue.append(phase_name)
    if affected.intersection(
        {"product", "architecture", "program_design", "slice_plan", "execution"}
    ):
        slices = state.get("slices")
        if isinstance(slices, list):
            affected.update(
                slice_state["id"]
                for slice_state in slices
                if isinstance(slice_state, dict)
                and isinstance(slice_state.get("id"), str)
            )
    preserved = {
        scope_id
        for scope_id in event.get("preserved_scope", [])
        if isinstance(scope_id, str)
    }
    return affected - preserved


def validate_history(state: dict[str, Any], errors: list[str]) -> None:
    """Validate the append-only event vocabulary, timestamps, and transitions."""

    history = state.get("history")
    if not isinstance(history, list):
        errors.append("history: must be a list")
        return
    if not history:
        errors.append("history: must begin with workflow_initialized")
        return
    first_event = history[0]
    if not isinstance(first_event, dict) or first_event.get("event") != "workflow_initialized":
        errors.append("history[0].event: first event must be workflow_initialized")

    prior_timestamp: datetime | None = None
    known_slice_ids = {
        slice_state.get("id")
        for slice_state in state.get("slices", [])
        if isinstance(slice_state, dict) and isinstance(slice_state.get("id"), str)
    }
    blocker_scopes_by_id: dict[str, set[str]] = {}
    latest_invalidation_at: dict[str, datetime] = {}
    phase_chain = (
        initial_phase_statuses(state.get("lane"))
        if state.get("lane") in LANES
        else {}
    )
    slice_chain = {slice_id: "pending" for slice_id in known_slice_ids}
    release_chain = (
        initial_release_state(state.get("lane"))
        if state.get("lane") in LANES
        else None
    )
    mode_chain = "incident" if state.get("lane") == "incident" else "normal"
    for index, event in enumerate(history):
        prefix = f"history[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        for key in ("at", "event", "detail"):
            value = event.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}.{key}: must be a non-empty string")
        timestamp = parse_utc_timestamp(event.get("at"))
        if timestamp is None:
            errors.append(f"{prefix}.at: must be an ISO UTC timestamp")
        elif prior_timestamp is not None and timestamp < prior_timestamp:
            errors.append(f"{prefix}.at: history timestamps must be non-decreasing")
        elif timestamp is not None:
            prior_timestamp = timestamp

        event_name = event.get("event")
        if event_name not in ALLOWED_HISTORY_EVENTS:
            errors.append(f"{prefix}.event: unknown event {event_name!r}")
            continue

        scope = event.get("scope")
        if scope is not None and (
            not isinstance(scope, list)
            or not scope
            or not all(isinstance(item, str) and item.strip() for item in scope)
        ):
            errors.append(
                f"{prefix}.scope: must be a non-empty list of non-empty strings when present"
            )
        if isinstance(scope, list) and len(scope) != len(set(scope)):
            errors.append(f"{prefix}.scope: duplicate scope ids are not allowed")
        preserved_scope = event.get("preserved_scope")
        if preserved_scope is not None and (
            event_name != "scope_invalidated"
            or not isinstance(preserved_scope, list)
            or not all(isinstance(item, str) and item.strip() for item in preserved_scope)
        ):
            errors.append(
                f"{prefix}.preserved_scope: permitted only on scope_invalidated and must be a string list"
            )
        if preserved_scope:
            preservation_evidence = event.get("preservation_evidence")
            if not isinstance(preservation_evidence, dict) or set(
                preservation_evidence
            ) != set(preserved_scope):
                errors.append(
                    f"{prefix}.preservation_evidence: must map every preserved scope to one evidence path"
                )
            elif not all(
                isinstance(reference, str) and reference.strip()
                for reference in preservation_evidence.values()
            ):
                errors.append(
                    f"{prefix}.preservation_evidence: every preserved scope requires a non-empty evidence path"
                )

        scope_required_events = {
            "phase_status_changed",
            "slice_status_changed",
            "scope_invalidated",
            "scope_revalidated",
            "blocker_added",
            "blocker_resolved",
        }
        if event_name in scope_required_events and not isinstance(scope, list):
            errors.append(f"{prefix}.scope: {event_name} requires a scope list")
            scope = []
        if event_name in {"scope_invalidated", "scope_revalidated"} and isinstance(
            scope, list
        ):
            allowed_recovery_scopes = set(PHASE_NAMES) | known_slice_ids
            unknown_scopes = sorted(set(scope) - allowed_recovery_scopes)
            if unknown_scopes:
                errors.append(
                    f"{prefix}.scope: recovery event names unknown phase/slice ids "
                    f"{', '.join(unknown_scopes)}"
                )

        transition = event.get("to")
        if event_name == "phase_status_changed":
            if transition not in ALLOWED_PHASE_STATUSES:
                errors.append(f"{prefix}.to: invalid phase status {transition!r}")
            if isinstance(scope, list) and any(item not in PHASE_NAMES for item in scope):
                errors.append(f"{prefix}.scope: phase transition must name phase ids")
            if event.get("from") not in ALLOWED_PHASE_STATUSES:
                errors.append(f"{prefix}.from: invalid phase status {event.get('from')!r}")
            elif transition not in PHASE_STATUS_TRANSITIONS.get(event.get("from"), set()):
                errors.append(
                    f"{prefix}: invalid phase transition {event.get('from')!r} -> {transition!r}"
                )
            if isinstance(scope, list):
                for scope_id in scope:
                    if scope_id in phase_chain and event.get("from") != phase_chain[scope_id]:
                        errors.append(
                            f"{prefix}.from: expected {phase_chain[scope_id]!r} for "
                            f"continuous history of {scope_id!r}"
                        )
                    if scope_id in PHASE_NAMES and transition in ALLOWED_PHASE_STATUSES:
                        phase_chain[scope_id] = transition
                    if scope_id in PHASE_NAMES and transition in ACTIVE_OR_TERMINAL_STATUSES:
                        approval_id = event.get("approval_id")
                        approvals = state.get("approvals")
                        approval = (
                            approvals.get(approval_id)
                            if isinstance(approvals, dict) and isinstance(approval_id, str)
                            else None
                        )
                        if not isinstance(approval_id, str) or not approval_id:
                            errors.append(
                                f"{prefix}.approval_id: approval-bound phase transition "
                                "requires an immutable approval id"
                            )
                        elif not isinstance(approval, dict):
                            errors.append(
                                f"{prefix}.approval_id: unknown approval {approval_id!r}"
                            )
                        else:
                            if not approval_scope_covers_id(approval, scope_id):
                                errors.append(
                                    f"{prefix}.approval_id: approval {approval_id!r} does "
                                    f"not cover phase {scope_id!r}"
                                )
                            approved_at = parse_utc_timestamp(approval.get("approved_at"))
                            if (
                                approved_at is None
                                or timestamp is None
                                or approved_at > timestamp
                            ):
                                errors.append(
                                    f"{prefix}.approval_id: approval must exist no later "
                                    "than the approval-bound phase transition"
                                )
        elif event_name == "slice_status_changed":
            if transition not in ALLOWED_SLICE_STATUSES:
                errors.append(f"{prefix}.to: invalid slice status {transition!r}")
            if isinstance(scope, list) and any(item not in known_slice_ids for item in scope):
                errors.append(f"{prefix}.scope: slice transition must name known slice ids")
            if event.get("from") not in ALLOWED_SLICE_STATUSES:
                errors.append(f"{prefix}.from: invalid slice status {event.get('from')!r}")
            elif transition not in SLICE_STATUS_TRANSITIONS.get(event.get("from"), set()):
                errors.append(
                    f"{prefix}: invalid slice transition {event.get('from')!r} -> {transition!r}"
                )
            if isinstance(scope, list):
                for scope_id in scope:
                    if scope_id in slice_chain and event.get("from") != slice_chain[scope_id]:
                        errors.append(
                            f"{prefix}.from: expected {slice_chain[scope_id]!r} for "
                            f"continuous history of {scope_id!r}"
                        )
                    if scope_id in known_slice_ids and transition in ALLOWED_SLICE_STATUSES:
                        slice_chain[scope_id] = transition
                    if scope_id in known_slice_ids and transition in {
                        "implementing",
                        "review-pending",
                        "verified",
                        "complete",
                    }:
                        approval_id = event.get("approval_id")
                        approvals = state.get("approvals")
                        approval = (
                            approvals.get(approval_id)
                            if isinstance(approvals, dict) and isinstance(approval_id, str)
                            else None
                        )
                        if not isinstance(approval_id, str) or not approval_id:
                            errors.append(
                                f"{prefix}.approval_id: approval-bound slice transition "
                                "requires an immutable approval id"
                            )
                        elif not isinstance(approval, dict):
                            errors.append(
                                f"{prefix}.approval_id: unknown approval {approval_id!r}"
                            )
                        else:
                            if not approval_scope_covers_id(approval, scope_id):
                                errors.append(
                                    f"{prefix}.approval_id: approval {approval_id!r} does "
                                    f"not cover slice {scope_id!r}"
                                )
                            approved_at = parse_utc_timestamp(approval.get("approved_at"))
                            if (
                                approved_at is None
                                or timestamp is None
                                or approved_at > timestamp
                            ):
                                errors.append(
                                    f"{prefix}.approval_id: approval must exist no later "
                                    "than the approval-bound slice transition"
                                )
        elif event_name == "scope_invalidated":
            if transition != "invalidated":
                errors.append(f"{prefix}.to: scope_invalidated requires 'invalidated'")
            if isinstance(scope, list) and timestamp is not None:
                for scope_id in scope:
                    if isinstance(scope_id, str):
                        latest_invalidation_at[scope_id] = timestamp
                        if scope_id in phase_chain:
                            phase_chain[scope_id] = "invalidated"
                        if scope_id in slice_chain:
                            slice_chain[scope_id] = "invalidated"
        elif event_name == "scope_revalidated":
            if transition != "resolved":
                errors.append(f"{prefix}.to: scope_revalidated requires 'resolved'")
            for key in ("resolution_evidence", "approval_id"):
                value = event.get(key)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{prefix}.{key}: scope_revalidated requires a value")
            resolution_kind = event.get("resolution_kind")
            if resolution_kind not in {"revised", "reaffirmed"}:
                errors.append(
                    f"{prefix}.resolution_kind: expected 'revised' or 'reaffirmed'"
                )
            if resolution_kind == "reaffirmed" and not is_concrete_value(
                event.get("reaffirmation_reason")
            ):
                errors.append(
                    f"{prefix}.reaffirmation_reason: reaffirmed scopes require a concrete rationale"
                )
            approval_id = event.get("approval_id")
            approvals = state.get("approvals")
            if (
                isinstance(approval_id, str)
                and isinstance(approvals, dict)
                and approval_id not in approvals
            ):
                errors.append(f"{prefix}.approval_id: unknown approval {approval_id!r}")
            if isinstance(scope, list) and isinstance(approval_id, str):
                for scope_id in scope:
                    approval = (
                        approvals.get(approval_id)
                        if isinstance(approvals, dict)
                        else None
                    )
                    if isinstance(scope_id, str) and (
                        not isinstance(approval, dict)
                        or not approval_scope_covers_id(approval, scope_id)
                    ):
                        errors.append(
                            f"{prefix}.approval_id: approval {approval_id!r} does not "
                            f"cover revalidated scope {scope_id!r}"
                        )
                    invalidated_at = controlling_invalidation_time(
                        state, event, scope_id
                    )
                    approved_at = (
                        parse_utc_timestamp(approval.get("approved_at"))
                        if isinstance(approval, dict)
                        else None
                    )
                    if invalidated_at is None:
                        errors.append(
                            f"{prefix}.scope: cannot revalidate {scope_id!r} without a prior invalidation"
                        )
                    elif approved_at is None or approved_at <= invalidated_at:
                        errors.append(
                            f"{prefix}.approval_id: revalidation approval must be issued "
                            f"after {scope_id!r} was invalidated"
                        )
                    elif timestamp is None or approved_at > timestamp:
                        errors.append(
                            f"{prefix}.approval_id: revalidation approval must be issued "
                            "no later than the scope_revalidated event"
                        )
        elif event_name == "blocker_added":
            if transition != "blocked":
                errors.append(f"{prefix}.to: blocker_added requires 'blocked'")
            if not isinstance(event.get("blocker_id"), str) or not event.get("blocker_id"):
                errors.append(f"{prefix}.blocker_id: blocker_added requires a blocker id")
            elif isinstance(scope, list):
                blocker_scopes_by_id[event["blocker_id"]] = {
                    item for item in scope if isinstance(item, str)
                }
        elif event_name == "blocker_resolved":
            if transition != "resolved":
                errors.append(f"{prefix}.to: blocker_resolved requires 'resolved'")
            for key in ("blocker_id", "resolution_evidence"):
                value = event.get(key)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{prefix}.{key}: blocker_resolved requires a value")
            blocker_id = event.get("blocker_id")
            if (
                isinstance(blocker_id, str)
                and blocker_id
                and isinstance(scope, list)
                and blocker_scopes_by_id.get(blocker_id)
                != {item for item in scope if isinstance(item, str)}
            ):
                errors.append(
                    f"{prefix}.blocker_id: must resolve a prior blocker with the same scope"
                )
        elif event_name == "release_state_changed":
            if event.get("from") not in RELEASE_STATES:
                errors.append(f"{prefix}.from: invalid release state {event.get('from')!r}")
            if transition not in RELEASE_STATES:
                errors.append(f"{prefix}.to: invalid release state {transition!r}")
            elif event.get("from") in RELEASE_STATES and transition not in RELEASE_STATE_TRANSITIONS.get(
                event.get("from"), set()
            ):
                errors.append(
                    f"{prefix}: invalid release transition {event.get('from')!r} -> {transition!r}"
                )
            if release_chain is not None and event.get("from") != release_chain:
                errors.append(
                    f"{prefix}.from: expected {release_chain!r} for continuous release history"
                )
            if transition in RELEASE_STATES:
                release_chain = transition
        elif event_name == "mode_changed":
            if event.get("from") not in ACTIVE_MODES:
                errors.append(f"{prefix}.from: invalid active mode {event.get('from')!r}")
            if transition not in ACTIVE_MODES:
                errors.append(f"{prefix}.to: invalid active mode {transition!r}")
            if event.get("from") != mode_chain:
                errors.append(
                    f"{prefix}.from: expected {mode_chain!r} for continuous mode history"
                )
            if transition in ACTIVE_MODES:
                mode_chain = transition
            if transition == "incident":
                if event.get("incident_record") != state.get("incident_record"):
                    errors.append(
                        f"{prefix}.incident_record: entry into Incident mode must bind "
                        "the current timestamped incident record"
                    )
        elif event_name == "approval_recorded":
            if not is_concrete_value(event.get("approval_id")):
                errors.append(f"{prefix}.approval_id: approval_recorded requires an id")
        elif event_name in {"evidence_recorded", "review_recorded"}:
            if not is_concrete_value(event.get("reference")):
                errors.append(f"{prefix}.reference: {event_name} requires a path")
            if not is_concrete_value(event.get("candidate_id")):
                errors.append(f"{prefix}.candidate_id: {event_name} requires a candidate")
        elif transition is not None:
            errors.append(f"{prefix}.to: {event_name} does not accept a transition")


def validate_history_consistency(state: dict[str, Any], errors: list[str]) -> None:
    """Reject claims that skip explicit invalidation or blocker resolution."""

    history = state.get("history")
    if not isinstance(history, list):
        return

    unresolved_invalidations: set[str] = set()
    unresolved_blocks: set[str] = set()
    latest_status_transition: dict[str, str] = {}
    latest_release_transition: str | None = None
    latest_mode_transition: str | None = None
    latest_invalidation_at: dict[str, datetime] = {}
    latest_revalidation_at: dict[str, datetime] = {}
    latest_revalidation_approval: dict[str, str] = {}
    propagation_requirements: list[
        tuple[datetime, set[str], set[str], dict[str, str]]
    ] = []
    open_blocker_ids: set[str] = set()
    recorded_approval_ids: set[str] = set()
    recorded_evidence: set[str] = set()
    recorded_reviews: set[str] = set()
    for event in history:
        if not isinstance(event, dict):
            continue
        event_name = event.get("event")
        if event_name not in ALLOWED_HISTORY_EVENTS:
            continue
        scope = event.get("scope")
        timestamp = parse_utc_timestamp(event.get("at"))
        if event_name == "release_state_changed" and isinstance(event.get("to"), str):
            latest_release_transition = event["to"]
        if event_name == "mode_changed" and isinstance(event.get("to"), str):
            latest_mode_transition = event["to"]
        if event_name == "blocker_added" and isinstance(event.get("blocker_id"), str):
            open_blocker_ids.add(event["blocker_id"])
        if event_name == "blocker_resolved" and isinstance(event.get("blocker_id"), str):
            open_blocker_ids.discard(event["blocker_id"])
        if event_name == "approval_recorded" and isinstance(event.get("approval_id"), str):
            recorded_approval_ids.add(event["approval_id"])
        if event_name == "evidence_recorded" and isinstance(event.get("reference"), str):
            recorded_evidence.add(event["reference"])
        if event_name == "review_recorded" and isinstance(event.get("reference"), str):
            recorded_reviews.add(event["reference"])
        if not isinstance(scope, list):
            continue
        transition = event.get("to")
        if event_name == "scope_invalidated" and timestamp is not None:
            preserved = {
                item
                for item in event.get("preserved_scope", [])
                if isinstance(item, str)
            }
            affected: set[str] = set()
            for scope_id in scope:
                if scope_id not in PHASE_NAMES:
                    continue
                queue = [scope_id]
                while queue:
                    current = queue.pop()
                    for phase_name, dependencies in PHASE_DEPENDENCIES.items():
                        if current in dependencies and phase_name not in affected:
                            affected.add(phase_name)
                            queue.append(phase_name)
                if scope_id in {"product", "architecture", "program_design", "slice_plan", "execution"}:
                    slices = state.get("slices")
                    if isinstance(slices, list):
                        affected.update(
                            slice_state.get("id")
                            for slice_state in slices
                            if isinstance(slice_state, dict)
                            and isinstance(slice_state.get("id"), str)
                        )
            preservation_evidence = event.get("preservation_evidence")
            propagation_requirements.append(
                (
                    timestamp,
                    affected - set(scope),
                    preserved,
                    preservation_evidence
                    if isinstance(preservation_evidence, dict)
                    else {},
                )
            )
        for scope_id in scope:
            if not isinstance(scope_id, str):
                continue
            if event_name in {"phase_status_changed", "slice_status_changed"} and isinstance(
                transition, str
            ):
                latest_status_transition[scope_id] = transition
            if transition == "invalidated" or event_name == "scope_invalidated":
                unresolved_invalidations.add(scope_id)
                if timestamp is not None:
                    latest_invalidation_at[scope_id] = timestamp
                if event_name == "scope_invalidated":
                    latest_status_transition[scope_id] = "invalidated"
            if event_name == "scope_revalidated":
                approval_id = event.get("approval_id")
                approvals = state.get("approvals")
                approval = (
                    approvals.get(approval_id)
                    if isinstance(approvals, dict) and isinstance(approval_id, str)
                    else None
                )
                if (
                    isinstance(approval_id, str)
                    and isinstance(approval, dict)
                    and approval_scope_covers_id(approval, scope_id)
                ):
                    unresolved_invalidations.discard(scope_id)
                    if timestamp is not None:
                        latest_revalidation_at[scope_id] = timestamp
                    latest_revalidation_approval[scope_id] = approval_id
            if transition == "blocked" or event_name == "blocker_added":
                unresolved_blocks.add(scope_id)
            if event_name == "blocker_resolved":
                unresolved_blocks.discard(scope_id)

    phases = state.get("phases")
    if isinstance(phases, dict):
        initial_statuses = (
            initial_phase_statuses(state.get("lane"))
            if state.get("lane") in LANES
            else {}
        )
        for phase_name, phase in phases.items():
            if not isinstance(phase, dict):
                continue
            status = phase.get("status")
            latest_status = latest_status_transition.get(phase_name)
            if status != initial_statuses.get(phase_name) and latest_status is None:
                errors.append(
                    f"phases.{phase_name}.status: current value {status!r} has no history transition"
                )
            if latest_status is not None and status != latest_status:
                errors.append(
                    f"phases.{phase_name}.status: current value {status!r} does not match "
                    f"latest recorded transition {latest_status!r}"
                )
            if status in ACTIVE_OR_TERMINAL_STATUSES and phase_name in unresolved_invalidations:
                errors.append(
                    f"phases.{phase_name}.status: terminal claim conflicts with "
                    "unresolved invalidation"
                )
            if status in ACTIVE_OR_TERMINAL_STATUSES and phase_name in unresolved_blocks:
                errors.append(
                    f"phases.{phase_name}.status: terminal claim conflicts with "
                    "unresolved blocker history"
                )

    slices = state.get("slices")
    if isinstance(slices, list):
        for index, slice_state in enumerate(slices):
            if not isinstance(slice_state, dict):
                continue
            slice_id = slice_state.get("id")
            status = slice_state.get("status")
            latest_status = latest_status_transition.get(slice_id)
            if status != "pending" and latest_status is None:
                errors.append(
                    f"slices[{index}].status: current value {status!r} has no history transition"
                )
            if latest_status is not None and status != latest_status:
                errors.append(
                    f"slices[{index}].status: current value {status!r} does not match "
                    f"latest recorded transition {latest_status!r}"
                )
            if (
                status in {"implementing", "review-pending", "verified", "complete"}
                and slice_id in unresolved_invalidations
            ):
                errors.append(
                    f"slices[{index}].status: terminal claim conflicts with unresolved invalidation"
                )
            if status in {"implementing", "review-pending", "verified", "complete"} and slice_id in unresolved_blocks:
                errors.append(
                    f"slices[{index}].status: terminal claim conflicts with "
                    "unresolved blocker history"
                )

    initial_release = (
        initial_release_state(state.get("lane")) if state.get("lane") in LANES else None
    )
    if state.get("release_state") != initial_release and latest_release_transition is None:
        errors.append(
            f"release_state: current value {state.get('release_state')!r} has no history transition"
        )
    elif latest_release_transition is not None and state.get("release_state") != latest_release_transition:
        errors.append(
            f"release_state: current value {state.get('release_state')!r} does not match "
            f"latest recorded transition {latest_release_transition!r}"
        )

    initial_mode = "incident" if state.get("lane") == "incident" else "normal"
    if state.get("active_mode") != initial_mode and latest_mode_transition is None:
        errors.append(
            f"active_mode: current value {state.get('active_mode')!r} has no history transition"
        )
    elif latest_mode_transition is not None and state.get("active_mode") != latest_mode_transition:
        errors.append(
            f"active_mode: current value {state.get('active_mode')!r} does not match "
            f"latest recorded transition {latest_mode_transition!r}"
        )
    incident_record = state.get("incident_record")
    if state.get("lane") != "incident" and isinstance(incident_record, str):
        mode_events = [
            event
            for event in history
            if isinstance(event, dict) and event.get("event") == "mode_changed"
        ]
        bound_entries = [
            event
            for event in mode_events
            if event.get("from") == "normal"
            and event.get("to") == "incident"
            and event.get("incident_record") == incident_record
        ]
        if not bound_entries:
            errors.append(
                "incident_record: Standard/Full historical incident records require "
                "a normal-to-incident mode transition bound to that record"
            )
        elif state.get("active_mode") == "normal":
            entry_index = mode_events.index(bound_entries[-1])
            if not any(
                event.get("from") == "incident" and event.get("to") == "normal"
                for event in mode_events[entry_index + 1 :]
            ):
                errors.append(
                    "incident_record: normal mode may resume only after a recorded "
                    "incident-to-normal transition"
                )

    approvals = state.get("approvals")
    active_scope_approvals: dict[str, str | None] = {}
    if isinstance(phases, dict):
        for phase_name, phase in phases.items():
            if isinstance(phase, dict) and phase.get("status") in ACTIVE_OR_TERMINAL_STATUSES:
                active_scope_approvals[phase_name] = phase.get("approval_id")
    if isinstance(slices, list):
        for slice_state in slices:
            if (
                isinstance(slice_state, dict)
                and slice_state.get("status")
                in {"implementing", "review-pending", "verified", "complete"}
                and isinstance(slice_state.get("id"), str)
            ):
                active_scope_approvals[slice_state["id"]] = slice_state.get("approval_id")
    for scope_id, approval_id in latest_revalidation_approval.items():
        if scope_id in active_scope_approvals and active_scope_approvals[scope_id] != approval_id:
            errors.append(
                f"history: latest revalidation for {scope_id!r} must use its current approval"
            )
    for invalidated_at, downstream_scopes, preserved_scopes, _ in propagation_requirements:
        for scope_id in sorted(downstream_scopes.intersection(active_scope_approvals)):
            revalidated_at = latest_revalidation_at.get(scope_id)
            approval_id = active_scope_approvals.get(scope_id)
            approval = approvals.get(approval_id) if isinstance(approvals, dict) else None
            approved_at = (
                parse_utc_timestamp(approval.get("approved_at"))
                if isinstance(approval, dict)
                else None
            )
            if (
                scope_id not in preserved_scopes
                and (revalidated_at is None or revalidated_at <= invalidated_at)
            ):
                errors.append(
                    f"history: downstream scope {scope_id!r} must be explicitly revalidated "
                    "after an upstream invalidation"
                )
            if approved_at is None or approved_at <= invalidated_at:
                errors.append(
                    f"history: downstream scope {scope_id!r} requires a current approval "
                    "issued after the upstream invalidation"
                )

    terminal_workflow = bool(
        isinstance(phases, dict)
        and (
            isinstance(phases.get("execution"), dict)
            and phases["execution"].get("status") == "complete"
            or isinstance(phases.get("release"), dict)
            and phases["release"].get("status") == "complete"
        )
    )
    if terminal_workflow:
        required_approval_ids: set[str] = set()
        required_evidence: set[str] = set()
        required_reviews: set[str] = set()
        for phase in phases.values() if isinstance(phases, dict) else []:
            if not isinstance(phase, dict):
                continue
            if isinstance(phase.get("approval_id"), str):
                required_approval_ids.add(phase["approval_id"])
            required_evidence.update(
                reference
                for reference in phase.get("evidence", [])
                if isinstance(reference, str)
            )
            required_reviews.update(
                reference
                for reference in phase.get("review_ids", [])
                if isinstance(reference, str)
            )
        for slice_state in slices if isinstance(slices, list) else []:
            if not isinstance(slice_state, dict):
                continue
            if isinstance(slice_state.get("approval_id"), str):
                required_approval_ids.add(slice_state["approval_id"])
            required_evidence.update(
                reference
                for reference in slice_state.get("evidence", [])
                if isinstance(reference, str)
            )
            required_reviews.update(
                reference
                for reference in slice_state.get("review_ids", [])
                if isinstance(reference, str)
            )
        for approval_id in sorted(required_approval_ids - recorded_approval_ids):
            errors.append(
                f"history: terminal workflow is missing approval_recorded for {approval_id!r}"
            )
        for reference in sorted(required_evidence - recorded_evidence):
            errors.append(
                f"history: terminal workflow is missing evidence_recorded for {reference!r}"
            )
        for reference in sorted(required_reviews - recorded_reviews):
            errors.append(
                f"history: terminal workflow is missing review_recorded for {reference!r}"
            )

    active_blockers = state.get("active_blockers")
    if isinstance(active_blockers, list):
        active_ids = {
            blocker.get("id")
            for blocker in active_blockers
            if isinstance(blocker, dict) and isinstance(blocker.get("id"), str)
        }
        for blocker_id in sorted(active_ids - open_blocker_ids):
            errors.append(
                f"active_blockers: blocker {blocker_id!r} has no unresolved blocker_added history"
            )
        for blocker_id in sorted(open_blocker_ids - active_ids):
            errors.append(
                f"history: unresolved blocker {blocker_id!r} is missing from active_blockers"
            )


def validate_break_glass(state: dict[str, Any], errors: list[str]) -> None:
    """Validate the narrowly scoped incident-only emergency authority record."""

    break_glass = state.get("break_glass")
    if break_glass is None:
        return
    if not isinstance(break_glass, dict):
        errors.append("break_glass: must be an object or null")
        return
    for key in (
        "id",
        "candidate_id",
        "action",
        "authorized_by",
        "authorized_at",
        "reason",
        "runbook",
        "expires_at",
        "post_review_due_at",
    ):
        value = break_glass.get(key)
        if not is_concrete_value(value):
            errors.append(f"break_glass.{key}: must be a concrete non-placeholder string")
    for key in ("authorized_at", "expires_at", "post_review_due_at"):
        if parse_utc_timestamp(break_glass.get(key)) is None:
            errors.append(f"break_glass.{key}: must be an ISO UTC timestamp")
    authorized_at = parse_utc_timestamp(break_glass.get("authorized_at"))
    expires_at = parse_utc_timestamp(break_glass.get("expires_at"))
    post_review_due_at = parse_utc_timestamp(break_glass.get("post_review_due_at"))
    if authorized_at is not None and expires_at is not None and expires_at <= authorized_at:
        errors.append("break_glass.expires_at: must be after authorized_at")
    if (
        authorized_at is not None
        and post_review_due_at is not None
        and post_review_due_at < authorized_at
    ):
        errors.append("break_glass.post_review_due_at: must not precede authorized_at")
    if (
        state.get("active_mode") != "incident"
        and authorized_at is not None
        and not incident_mode_covers(state, authorized_at, authorized_at)
    ):
        errors.append(
            "break_glass: retained authority requires Incident mode to cover authorization time"
        )
    scope = break_glass.get("scope")
    if not isinstance(scope, list) or not scope or not all(
        item in {"staging", "production"} for item in scope
    ):
        errors.append(
            "break_glass.scope: must be a non-empty list containing only staging or production"
        )


def has_break_glass_authority(state: dict[str, Any], environment: str) -> bool:
    """Return whether a structurally valid emergency record covers an environment."""

    break_glass = state.get("break_glass")
    if not isinstance(break_glass, dict):
        return False
    required_strings = (
        "id",
        "candidate_id",
        "action",
        "authorized_by",
        "reason",
        "runbook",
    )
    if any(
        not is_concrete_value(break_glass.get(key))
        for key in required_strings
    ):
        return False
    authorized_at = parse_utc_timestamp(break_glass.get("authorized_at"))
    expires_at = parse_utc_timestamp(break_glass.get("expires_at"))
    post_review_due_at = parse_utc_timestamp(break_glass.get("post_review_due_at"))
    scope = break_glass.get("scope")
    phases = state.get("phases")
    release = phases.get("release") if isinstance(phases, dict) else None
    release_candidate = release.get("candidate_id") if isinstance(release, dict) else None
    return bool(
        authorized_at
        and expires_at
        and post_review_due_at
        and expires_at > authorized_at
        and post_review_due_at >= authorized_at
        and isinstance(scope, list)
        and environment in scope
        and isinstance(release_candidate, str)
        and break_glass.get("candidate_id") == release_candidate
    )


def incident_mode_covers(
    state: dict[str, Any], start: datetime, end: datetime
) -> bool:
    """Return whether append-only mode history covers an entire incident interval."""

    created_at = parse_utc_timestamp(state.get("created_at"))
    interval_start = created_at if state.get("lane") == "incident" else None
    intervals: list[tuple[datetime, datetime | None]] = []
    history = state.get("history")
    if isinstance(history, list):
        for event in history:
            if not isinstance(event, dict) or event.get("event") != "mode_changed":
                continue
            event_at = parse_utc_timestamp(event.get("at"))
            if event_at is None:
                continue
            if event.get("from") == "normal" and event.get("to") == "incident":
                interval_start = event_at
            elif (
                event.get("from") == "incident"
                and event.get("to") == "normal"
                and interval_start is not None
            ):
                intervals.append((interval_start, event_at))
                interval_start = None
    if interval_start is not None:
        intervals.append((interval_start, None))
    return any(
        interval_begin <= start
        and (interval_end is None or interval_end >= end)
        for interval_begin, interval_end in intervals
    )


def environment_is_authorized(state: dict[str, Any], environment: str) -> bool:
    """Read the machine-checkable authorization bit from the active envelope."""

    envelope = state.get("approval_envelope")
    if not isinstance(envelope, dict):
        return False
    boundaries = envelope.get("environment_boundary")
    if not isinstance(boundaries, dict):
        return False
    boundary = boundaries.get(environment)
    return isinstance(boundary, dict) and boundary.get("authorized") is True


def validate_release_consistency(state: dict[str, Any], errors: list[str]) -> None:
    """Enforce bidirectional release-state, phase, lineage, proof, and authority rules."""

    release_state = state.get("release_state")
    phases = state.get("phases")
    if release_state not in RELEASE_STATES or not isinstance(phases, dict):
        return

    execution = phases.get("execution")
    release = phases.get("release")
    if not isinstance(execution, dict) or not isinstance(release, dict):
        return
    execution_status = execution.get("status")
    release_status = release.get("status")
    execution_reviews = execution.get("review_ids")

    allowed_release_phase_statuses = {
        "not-in-scope": {"not-needed"},
        "planning": {"pending", "researching", "proposed", "approved", "blocked", "invalidated"},
        "unmitigated": {"pending", "researching", "blocked", "invalidated"},
        "contained": {"implementing", "verified", "complete", "blocked"},
        "local-candidate": {"pending", "researching", "proposed", "approved", "blocked"},
        "release-candidate": {"approved", "implementing", "verified", "complete", "blocked"},
        "staged": {"implementing", "verified", "complete", "blocked"},
        "deployed": {"implementing", "verified", "complete", "blocked"},
        "production-observed": {"complete"},
    }
    allowed_statuses = allowed_release_phase_statuses[release_state]
    if release_status not in allowed_statuses:
        errors.append(
            f"release_state: {release_state!r} is inconsistent with release phase "
            f"status {release_status!r}; expected one of {', '.join(sorted(allowed_statuses))}"
        )

    if release_state in {"unmitigated", "contained"} and state.get("active_mode") != "incident":
        errors.append(f"release_state: {release_state!r} is reserved for Incident mode")

    if (
        release_state in {"release-candidate", "staged", "deployed", "production-observed"}
        and not release.get("approval_id")
    ):
        errors.append(
            f"release_state: {release_state!r} requires approval of the current release artifact"
        )

    candidate_states = {
        "local-candidate",
        "release-candidate",
        "staged",
        "deployed",
        "production-observed",
    }
    if release_state in candidate_states and execution_status not in {"verified", "complete"}:
        errors.append(
            f"release_state: {release_state!r} requires execution to be verified or complete"
        )
    if release_state == "contained" and execution_status not in {
        "implementing",
        "verified",
        "complete",
    }:
        errors.append(
            "release_state: 'contained' requires an identified mitigation in execution"
        )

    if release_state == "production-observed" and execution_status != "complete":
        errors.append(
            "release_state: 'production-observed' requires execution phase 'complete'"
        )

    e3_states = {"release-candidate", "staged", "deployed", "production-observed"}
    if release_state in e3_states:
        if not isinstance(execution_reviews, list) or not execution_reviews:
            errors.append(
                f"release_state: {release_state!r} requires an integrated execution review"
            )
        slices = state.get("slices")
        if isinstance(slices, list) and any(
            not isinstance(slice_state, dict)
            or not isinstance(slice_state.get("review_ids"), list)
            or not slice_state.get("review_ids")
            for slice_state in slices
        ):
            errors.append(
                f"release_state: {release_state!r} requires every slice to have review evidence"
            )

    if release_state in {
        "contained",
        "release-candidate",
        "staged",
        "deployed",
        "production-observed",
    }:
        execution_candidate = execution.get("candidate_id")
        release_candidate = release.get("candidate_id")
        if not isinstance(release_candidate, str) or not release_candidate:
            errors.append(
                f"release_state: {release_state!r} requires a release candidate identity"
            )
        if not isinstance(execution_candidate, str) or not execution_candidate:
            errors.append(
                f"release_state: {release_state!r} requires an execution candidate identity"
            )
        if (
            isinstance(execution_candidate, str)
            and execution_candidate
            and isinstance(release_candidate, str)
            and release_candidate
            and release_candidate != execution_candidate
        ):
            errors.append(
                "phases.release.candidate_id: must exactly match the verified execution candidate"
            )

    if release_state in {"contained", "staged", "deployed", "production-observed"}:
        release_evidence = release.get("evidence")
        if not isinstance(release_evidence, list) or not release_evidence:
            errors.append(f"release_state: {release_state!r} requires release evidence")

    required_environment = {
        "contained": "production",
        "staged": "staging",
        "deployed": "production",
        "production-observed": "production",
    }.get(release_state)
    if required_environment and not environment_is_authorized(
        state, required_environment
    ) and not has_break_glass_authority(state, required_environment):
        errors.append(
            f"release_state: {release_state!r} requires explicit {required_environment} "
            "authorization in the current envelope or Incident break-glass record"
        )


def validate_state(state: dict[str, Any]) -> list[str]:
    """Return every structural and workflow-consistency error in state."""

    errors: list[str] = []
    if state.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version: expected {SCHEMA_VERSION}")

    for key in ("feature_name", "slug", "created_at", "updated_at"):
        require_non_empty_string(state, key, errors)
    validate_state_timestamps(state, errors)

    lane = state.get("lane")
    if lane not in LANES:
        errors.append(f"lane: expected one of {', '.join(LANES)}")

    active_mode = state.get("active_mode")
    if active_mode not in ACTIVE_MODES:
        errors.append(f"active_mode: expected one of {', '.join(ACTIVE_MODES)}")

    release_state = state.get("release_state")
    if release_state not in RELEASE_STATES:
        errors.append(f"release_state: expected one of {', '.join(RELEASE_STATES)}")

    validate_approval_envelope(state, errors)
    validate_requested_release_state(state, errors)
    validate_candidate_lineage(state, errors)
    validate_operational_obligations(state, errors)
    validate_incident_record(state, errors)
    approvals = validate_approvals(state, errors)
    validate_envelope_approval(state, approvals, errors)
    validate_phases(state, approvals, errors)
    validate_slices(state, approvals, errors)
    validate_execution_consistency(state, errors)
    validate_break_glass(state, errors)
    validate_release_consistency(state, errors)
    validate_active_blockers(state, errors)
    validate_blocker_consistency(state, errors)
    validate_history(state, errors)
    validate_history_consistency(state, errors)

    return errors


def resolve_workflow_reference(
    workflow_directory: Path,
    reference: str,
    prefix: str,
    errors: list[str],
    *,
    allow_directory: bool = False,
    must_exist: bool = True,
) -> Path | None:
    """Resolve a reference without escape, symlink indirection, or type confusion."""

    reference_path = Path(reference)
    if reference_path.is_absolute() or reference_path == Path("."):
        errors.append(f"{prefix}: path must be relative to the workflow directory: {reference}")
        return None
    if ".." in reference_path.parts:
        errors.append(f"{prefix}: path escapes the workflow directory: {reference}")
        return None

    try:
        workflow_root = workflow_directory.resolve(strict=True)
    except OSError as error:
        errors.append(f"{prefix}: unable to resolve workflow directory: {error}")
        return None
    if workflow_directory.is_symlink():
        errors.append(f"{prefix}: workflow directory must not be a symlink")
        return None

    unresolved = workflow_root / reference_path
    try:
        resolved = unresolved.resolve(strict=False)
    except OSError as error:
        errors.append(f"{prefix}: unable to resolve path {reference!r}: {error}")
        return None
    try:
        resolved.relative_to(workflow_root)
    except ValueError:
        errors.append(f"{prefix}: path escapes the workflow directory: {reference}")
        return None

    current = workflow_root
    for component in reference_path.parts:
        if component in {".", ".."}:
            continue
        current = current / component
        try:
            if current.is_symlink():
                errors.append(f"{prefix}: symlinks are not allowed: {reference}")
                return None
        except OSError as error:
            errors.append(f"{prefix}: unable to inspect path {reference!r}: {error}")
            return None
        if not os.path.lexists(current):
            break

    if not must_exist:
        return resolved
    if not resolved.exists():
        errors.append(f"{prefix}: referenced file does not exist: {reference}")
        return None
    if allow_directory:
        if not resolved.is_dir():
            errors.append(f"{prefix}: expected a directory: {reference}")
            return None
    elif not resolved.is_file():
        errors.append(f"{prefix}: expected a regular file: {reference}")
        return None
    return resolved


def parse_review_fields(review_path: Path) -> dict[str, str]:
    """Parse the review contract's list fields from a Markdown artifact."""

    fields: dict[str, str] = {}
    duplicate_fields: set[str] = set()
    for line in review_path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^- ([^:]+):\s*(.*)$", line)
        if match:
            field_name = match.group(1).strip()
            if field_name in fields:
                duplicate_fields.add(field_name)
            fields[field_name] = match.group(2).strip()
    if duplicate_fields:
        fields["_duplicate_fields"] = ", ".join(sorted(duplicate_fields))
    return fields


def parse_markdown_sections(path: Path) -> dict[str, str]:
    """Return level-two section bodies for fail-closed artifact validation."""

    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}


def validate_required_sections(
    path: Path,
    prefix: str,
    required_sections: set[str],
    errors: list[str],
) -> None:
    """Require named Markdown sections with substantive, non-placeholder bodies."""

    try:
        sections = parse_markdown_sections(path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read UTF-8 artifact sections: {error}")
        return
    for section in sorted(required_sections):
        body = sections.get(section)
        if not isinstance(body, str) or not body.strip():
            errors.append(f"{prefix}: missing or empty required section {section!r}")
            continue
        plain_body = re.sub(r"[#>*_`\[\](){}|+-]", " ", body).strip()
        if (
            not is_concrete_value(plain_body)
            or len(plain_body) < 24
            or len(re.findall(r"[A-Za-z0-9]+", plain_body)) < 4
        ):
            errors.append(
                f"{prefix}: section {section!r} must contain a substantive, "
                "task-specific statement"
            )
        elif not (
            re.search(r"(?m)^[-*]\s+[^:\n]{2,}:\s*\S+", body)
            or re.search(r"(?m)^(?:[-*]|\d+\.)\s+(?:\[[ xX]\]\s+)?\S.{10,}$", body)
            or "```" in body
            or re.search(r"(?m)^\|.+\|$", body)
        ):
            errors.append(
                f"{prefix}: section {section!r} must expose at least one named "
                "field, code contract, or table rather than generic prose"
            )


def validate_phase_content_contract(
    path: Path,
    phase_name: str,
    prefix: str,
    errors: list[str],
) -> None:
    """Require the review surfaces promised by each Full phase template."""

    requirements = PHASE_CONTENT_REQUIREMENTS.get(phase_name)
    if not requirements:
        return
    try:
        content = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read phase content contract: {error}")
        return
    for pattern, description in requirements:
        if re.search(pattern, content) is None:
            errors.append(
                f"{prefix}: {phase_name} artifact must expose {description}; "
                "generic section filler is not a decision contract"
            )


def validate_artifact_identity(
    path: Path,
    state: dict[str, Any],
    prefix: str,
    errors: list[str],
) -> None:
    """Validate the durable identity block shared by factory artifacts."""

    try:
        fields = parse_review_fields(path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read artifact identity: {error}")
        return
    required = (
        "Feature",
        "Slug",
        "Artifact version",
        "Status",
        "Owner",
        "Candidate/base",
        "Depends on",
        "Updated at",
    )
    for field_name in required:
        value = fields.get(field_name)
        if not isinstance(value, str) or not value.strip() or re.search(r"<[^>]+>", value):
            errors.append(f"{prefix}: artifact identity field {field_name!r} must be concrete")
    if fields.get("Feature") != state.get("feature_name"):
        errors.append(f"{prefix}: Feature must match factory-state.json")
    if fields.get("Slug") != state.get("slug"):
        errors.append(f"{prefix}: Slug must match factory-state.json")
    if normalize_artifact_version(fields.get("Artifact version")) is None:
        errors.append(f"{prefix}: Artifact version must be a positive integer")
    if fields.get("Status") not in {
        "draft",
        "proposed",
        "approved",
        "invalidated",
        "verified",
        "superseded",
    }:
        errors.append(f"{prefix}: Status is not a supported artifact status")
    if parse_utc_timestamp(fields.get("Updated at")) is None:
        errors.append(f"{prefix}: Updated at must be an ISO UTC timestamp")


def validate_concrete_artifact_fields(
    path: Path,
    prefix: str,
    required_fields: Sequence[str],
    errors: list[str],
) -> dict[str, str]:
    """Require a flat artifact contract to contain substantive named fields."""

    try:
        fields = parse_review_fields(path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read artifact fields: {error}")
        return {}
    for field_name in required_fields:
        if not is_concrete_value(fields.get(field_name)):
            errors.append(f"{prefix}: artifact field {field_name!r} must be concrete")
    return fields


def validate_brief_file(
    path: Path,
    state: dict[str, Any],
    prefix: str,
    errors: list[str],
) -> None:
    """Validate the restartable brief and bind it to the requested boundary."""

    validate_artifact_identity(path, state, prefix, errors)
    validate_required_sections(path, prefix, BRIEF_REQUIRED_SECTIONS, errors)
    fields = validate_concrete_artifact_fields(
        path,
        prefix,
        ("Requested release boundary",),
        errors,
    )
    if fields.get("Requested release boundary") != state.get("requested_release_state"):
        errors.append(
            f"{prefix}: Requested release boundary must match factory-state.json"
        )


def validate_incident_record_file(
    path: Path,
    state: dict[str, Any],
    prefix: str,
    errors: list[str],
) -> None:
    """Require an incident record that remains useful after containment ends."""

    validate_artifact_identity(path, state, prefix, errors)
    validate_required_sections(path, prefix, INCIDENT_REQUIRED_SECTIONS, errors)
    fields = validate_concrete_artifact_fields(
        path,
        prefix,
        ("Linked Standard/Full durable-fix workflow",),
        errors,
    )
    durable_fix = fields.get("Linked Standard/Full durable-fix workflow", "")
    phases = state.get("phases")
    release_phase = phases.get("release") if isinstance(phases, dict) else None
    terminal_incident = bool(
        state.get("release_state") == "production-observed"
        or (
            isinstance(release_phase, dict)
            and release_phase.get("status") == "complete"
        )
    )
    if terminal_incident and re.search(
        r"\b(?:pending|planned|later|after containment|to be created)\b",
        durable_fix,
        re.I,
    ):
        errors.append(
            f"{prefix}: completed Incident work requires a concrete linked durable-fix "
            "workflow or an approved no-further-repair disposition"
        )
    if durable_fix.startswith("approved-no-further-repair:"):
        approval_id = durable_fix.removeprefix("approved-no-further-repair:").strip()
        approvals = state.get("approvals")
        approval = approvals.get(approval_id) if isinstance(approvals, dict) else None
        scope = approval.get("scope") if isinstance(approval, dict) else None
        if not isinstance(scope, list) or "incident_no_further_repair" not in scope:
            errors.append(
                f"{prefix}: no-further-repair disposition must name an approval scoped "
                "to incident_no_further_repair"
            )
    elif terminal_incident and is_concrete_value(durable_fix):
        workflow_directory = path.parent.parent
        durable_state_path = resolve_workflow_reference(
            workflow_directory,
            durable_fix,
            f"{prefix}.Linked Standard/Full durable-fix workflow",
            errors,
        )
        if durable_state_path is not None:
            try:
                durable_state = json.loads(durable_state_path.read_text(encoding="utf-8"))
            except (UnicodeDecodeError, OSError, json.JSONDecodeError) as error:
                errors.append(f"{prefix}: durable-fix workflow state is unreadable: {error}")
            else:
                if not isinstance(durable_state, dict) or durable_state.get("lane") not in {
                    "standard",
                    "full",
                }:
                    errors.append(
                        f"{prefix}: durable-fix workflow must resolve to Standard/Full state"
                    )
                elif durable_errors := validate_state(durable_state):
                    errors.append(
                        f"{prefix}: durable-fix workflow state is invalid: {durable_errors[0]}"
                    )


def validate_slice_plan_file(
    path: Path,
    state: dict[str, Any],
    prefix: str,
    errors: list[str],
) -> None:
    """Require a versioned slice plan to contain at least one substantive slice."""

    validate_artifact_identity(path, state, prefix, errors)
    try:
        sections = parse_markdown_sections(path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read slice plan: {error}")
        return
    slice_bodies = [
        body
        for heading, body in sections.items()
        if heading.lower().startswith("slice ") and body.strip()
    ]
    if not slice_bodies:
        errors.append(f"{prefix}: slice plan requires at least one non-empty '## Slice ...' section")


def parse_approved_slice_ids(path: Path) -> set[str]:
    """Extract stable slice ids from headings or explicit Slice ID fields."""

    slice_ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(
            r"^(?:#{2,3}\s+Slice\s+|-\s*Slice ID:\s*)([A-Za-z0-9][A-Za-z0-9._-]*)",
            line,
            re.I,
        )
        if not match:
            continue
        slice_id = match.group(1)
        if slice_id.isdigit():
            slice_id = f"slice-{slice_id}"
        slice_ids.add(slice_id)
    return slice_ids


def scope_artifact_and_approval(
    state: dict[str, Any], scope_id: str
) -> tuple[str | None, str | None]:
    """Return the canonical artifact and current approval for a phase or slice scope."""

    phases = state.get("phases")
    if scope_id in PHASE_NAMES and isinstance(phases, dict):
        phase = phases.get(scope_id)
        if isinstance(phase, dict):
            artifact = phase.get("artifact")
            approval_id = phase.get("approval_id")
            return (
                artifact if isinstance(artifact, str) else None,
                approval_id if isinstance(approval_id, str) else None,
            )
    slices = state.get("slices")
    if isinstance(slices, list):
        for slice_state in slices:
            if isinstance(slice_state, dict) and slice_state.get("id") == scope_id:
                artifact = slice_state.get("artifact")
                approval_id = slice_state.get("approval_id")
                return (
                    artifact if isinstance(artifact, str) else None,
                    approval_id if isinstance(approval_id, str) else None,
                )
    return None, None


def controlling_invalidation_time(
    state: dict[str, Any], event: dict[str, Any], scope_id: str
) -> datetime | None:
    """Return the latest direct or dependency-propagated invalidation before an event."""

    latest: datetime | None = None
    history = state.get("history")
    if not isinstance(history, list):
        return None
    for candidate in history:
        if candidate is event:
            break
        if (
            isinstance(candidate, dict)
            and candidate.get("event") == "scope_invalidated"
            and scope_id in invalidation_affected_scopes(state, candidate)
        ):
            timestamp = parse_utc_timestamp(candidate.get("at"))
            if timestamp is not None:
                latest = timestamp
    return latest


def latest_revalidation_event_for_scope(
    state: dict[str, Any], scope_id: str
) -> dict[str, Any] | None:
    """Return the latest append-only revalidation event naming a scope."""

    history = state.get("history")
    if not isinstance(history, list):
        return None
    matches = [
        event
        for event in history
        if isinstance(event, dict)
        and event.get("event") == "scope_revalidated"
        and isinstance(event.get("scope"), list)
        and scope_id in event["scope"]
    ]
    return matches[-1] if matches else None


def validate_resolution_evidence(
    path: Path,
    state: dict[str, Any],
    event: dict[str, Any],
    workflow_directory: Path,
    prefix: str,
    errors: list[str],
) -> None:
    """Require revalidation proof to bind scope, invalidation, and current artifact."""

    try:
        fields = parse_review_fields(path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read resolution evidence: {error}")
        return
    for field_name in (
        "Scope",
        "Invalidated at",
        "Resolution",
        "Current artifact",
        "Current artifact version",
        "Current artifact sha256",
        "Evidence",
    ):
        if not is_concrete_value(fields.get(field_name)):
            errors.append(f"{prefix}: resolution field {field_name!r} must be concrete")
    recorded_invalidation = parse_utc_timestamp(fields.get("Invalidated at"))
    if recorded_invalidation is None:
        errors.append(f"{prefix}: Invalidated at must be an ISO UTC timestamp")
    if fields.get("Resolution") not in {"revised", "reaffirmed"}:
        errors.append(f"{prefix}: Resolution must be revised or reaffirmed")
    if fields.get("Resolution") != event.get("resolution_kind"):
        errors.append(f"{prefix}: Resolution must match the scope_revalidated event")
    scope = event.get("scope")
    if isinstance(scope, list) and fields.get("Scope") != ",".join(scope):
        errors.append(f"{prefix}: Scope must exactly match the revalidated scope list")
    if isinstance(scope, list):
        if len(scope) != 1:
            errors.append(
                f"{prefix}: resolution evidence must bind exactly one revalidated scope"
            )
        for scope_id in scope:
            if not isinstance(scope_id, str):
                continue
            controlling_at = controlling_invalidation_time(state, event, scope_id)
            if controlling_at is None or recorded_invalidation != controlling_at:
                errors.append(
                    f"{prefix}: Invalidated at must match the controlling invalidation "
                    f"for {scope_id!r}"
                )
            if latest_revalidation_event_for_scope(state, scope_id) is event:
                canonical_artifact, current_approval_id = scope_artifact_and_approval(
                    state, scope_id
                )
                if fields.get("Current artifact") != canonical_artifact:
                    errors.append(
                        f"{prefix}: Current artifact must be the canonical artifact for "
                        f"{scope_id!r}"
                    )
                if event.get("approval_id") != current_approval_id:
                    errors.append(
                        f"{prefix}: latest revalidation approval must be the scope's "
                        "current approval"
                    )
    digest = fields.get("Current artifact sha256")
    if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
        errors.append(f"{prefix}: Current artifact sha256 must be lowercase SHA-256")
    approval_id = event.get("approval_id")
    approvals = state.get("approvals")
    approval = approvals.get(approval_id) if isinstance(approvals, dict) else None
    artifacts = approval.get("artifacts") if isinstance(approval, dict) else None
    if isinstance(artifacts, list):
        binding = next(
            (
                artifact
                for artifact in artifacts
                if isinstance(artifact, dict)
                and artifact.get("path") == fields.get("Current artifact")
            ),
            None,
        )
        if not isinstance(binding, dict):
            errors.append(f"{prefix}: current approval does not bind the resolved artifact")
        elif (
            normalize_artifact_version(binding.get("version"))
            != normalize_artifact_version(fields.get("Current artifact version"))
            or binding.get("sha256") != digest
        ):
            errors.append(f"{prefix}: resolved artifact version/hash does not match approval")
    reference = fields.get("Current artifact")
    scope_ids = event.get("scope")
    require_current_bytes = bool(
        isinstance(scope_ids, list)
        and len(scope_ids) == 1
        and isinstance(scope_ids[0], str)
        and latest_revalidation_event_for_scope(state, scope_ids[0]) is event
    )
    if require_current_bytes and isinstance(reference, str) and reference:
        artifact_path = resolve_workflow_reference(
            workflow_directory,
            reference,
            f"{prefix}.Current artifact",
            errors,
        )
        if artifact_path is not None:
            try:
                if file_sha256(artifact_path) != digest:
                    errors.append(f"{prefix}: Current artifact sha256 does not match its bytes")
            except OSError as error:
                errors.append(f"{prefix}: unable to hash current artifact: {error}")


def validate_preservation_evidence(
    path: Path,
    scope_id: str,
    state: dict[str, Any],
    invalidation_event: dict[str, Any],
    workflow_directory: Path,
    prefix: str,
    errors: list[str],
) -> None:
    """Require preserved descendants to carry scope-specific immutable proof."""

    try:
        fields = parse_review_fields(path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read preservation evidence: {error}")
        return
    for field_name in (
        "Scope",
        "Invalidation",
        "Preserved artifact",
        "Preserved artifact version",
        "Preserved artifact sha256",
        "Dependency impact",
        "Evidence",
    ):
        if not is_concrete_value(fields.get(field_name)):
            errors.append(f"{prefix}: preservation field {field_name!r} must be concrete")
    if fields.get("Scope") != scope_id:
        errors.append(f"{prefix}: Scope must match preserved scope {scope_id!r}")
    if fields.get("Invalidation") != invalidation_event.get("at"):
        errors.append(
            f"{prefix}: Invalidation must exactly match the controlling event timestamp"
        )
    canonical_artifact, approval_id = scope_artifact_and_approval(state, scope_id)
    if fields.get("Preserved artifact") != canonical_artifact:
        errors.append(
            f"{prefix}: Preserved artifact must be the canonical artifact for {scope_id!r}"
        )
    digest = fields.get("Preserved artifact sha256")
    if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
        errors.append(f"{prefix}: Preserved artifact sha256 must be lowercase SHA-256")
    reference = fields.get("Preserved artifact")
    if isinstance(reference, str) and reference:
        artifact_path = resolve_workflow_reference(
            workflow_directory,
            reference,
            f"{prefix}.Preserved artifact",
            errors,
        )
        if artifact_path is not None:
            try:
                if file_sha256(artifact_path) != digest:
                    errors.append(f"{prefix}: preserved artifact sha256 does not match its bytes")
            except OSError as error:
                errors.append(f"{prefix}: unable to hash preserved artifact: {error}")
    approvals = state.get("approvals")
    approval = approvals.get(approval_id) if isinstance(approvals, dict) else None
    approved_at = (
        parse_utc_timestamp(approval.get("approved_at"))
        if isinstance(approval, dict)
        else None
    )
    invalidated_at = parse_utc_timestamp(invalidation_event.get("at"))
    if approved_at is None or invalidated_at is None or approved_at <= invalidated_at:
        errors.append(
            f"{prefix}: preserved scope requires a current approval issued after invalidation"
        )
    artifacts = approval.get("artifacts") if isinstance(approval, dict) else None
    binding = next(
        (
            artifact
            for artifact in (artifacts if isinstance(artifacts, list) else [])
            if isinstance(artifact, dict) and artifact.get("path") == canonical_artifact
        ),
        None,
    )
    if not isinstance(binding, dict):
        errors.append(f"{prefix}: current approval does not bind the preserved artifact")
    elif (
        normalize_artifact_version(binding.get("version"))
        != normalize_artifact_version(fields.get("Preserved artifact version"))
        or binding.get("sha256") != digest
    ):
        errors.append(f"{prefix}: preserved artifact version/hash does not match approval")


def validate_nonempty_control_artifact(
    path: Path,
    prefix: str,
    errors: list[str],
) -> None:
    """Reject empty or placeholder-only control evidence."""

    try:
        text = path.read_text(encoding="utf-8").strip()
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read control artifact: {error}")
        return
    if not text or re.fullmatch(r"(?:<[^>]+>|pending|tbd|todo)", text, re.I):
        errors.append(f"{prefix}: control artifact must contain substantive evidence")


def canonical_jsonl_sha256(records: list[dict[str, Any]]) -> str:
    """Hash canonical JSONL records so ledger integrity fields are reproducible."""

    payload = "".join(
        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
        for record in records
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_operational_ledger(
    path: Path,
    obligation_name: str,
    candidate_id: str | None,
    state: dict[str, Any],
    prefix: str,
    errors: list[str],
    seen_item_ids: set[tuple[str, ...]] | None = None,
) -> None:
    """Parse the append-only JSONL envelope and terminal summary for an obligation."""

    approvals = state.get("approvals")
    if not isinstance(approvals, dict):
        approvals = {}

    try:
        raw_lines = path.read_text(encoding="utf-8").splitlines()
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read UTF-8 JSONL ledger: {error}")
        return
    if not raw_lines or any(not line.strip() for line in raw_lines):
        errors.append(f"{prefix}: ledger must contain non-empty JSONL records")
        return
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(raw_lines, start=1):
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            errors.append(f"{prefix}: line {line_number} is not valid JSON: {error.msg}")
            continue
        if not isinstance(record, dict):
            errors.append(f"{prefix}: line {line_number} must be a JSON object")
            continue
        records.append(record)
    if len(records) < 3:
        errors.append(
            f"{prefix}: complete ledger requires an execution header, at least one "
            "substantive entry, and a terminal summary"
        )
        return
    header = records[0]
    summary = records[-1]
    required_header = (
        "record_type",
        "schema_version",
        "obligation",
        "execution_id",
        "candidate",
        "environment",
        "approval_id",
        "started_at",
        "input_manifest_sha256",
    )
    for field_name in required_header:
        if field_name not in header:
            errors.append(f"{prefix}: execution header is missing {field_name!r}")
    if header.get("record_type") != "execution" or header.get("schema_version") != 1:
        errors.append(f"{prefix}: first record must be an execution record with schema_version 1")
    if header.get("obligation") != obligation_name:
        errors.append(f"{prefix}: execution obligation must equal {obligation_name!r}")
    for field_name in ("execution_id", "candidate", "environment", "approval_id"):
        if not is_concrete_value(header.get(field_name)):
            errors.append(f"{prefix}: execution header field {field_name!r} must be concrete")
    if header.get("environment") not in {
        "local",
        "test_sandbox",
        "staging",
        "production",
    }:
        errors.append(f"{prefix}: execution environment is not supported")
    if candidate_id and header.get("candidate") != candidate_id:
        errors.append(f"{prefix}: execution candidate does not match current release candidate")
    approval_id = header.get("approval_id")
    approval = approvals.get(approval_id) if isinstance(approval_id, str) else None
    if not isinstance(approval, dict):
        errors.append(f"{prefix}: execution approval_id is not present in approvals")
    else:
        validate_referenced_approval_binding(
            state,
            approval_id,
            approval,
            f"{prefix}.approval_id",
            errors,
        )
        scope = approval.get("scope")
        if not isinstance(scope, list) or not {obligation_name, "release"}.intersection(
            scope
        ):
            errors.append(
                f"{prefix}: execution approval must explicitly cover {obligation_name!r} "
                "or release"
            )
    started_at = parse_utc_timestamp(header.get("started_at"))
    if started_at is None:
        errors.append(f"{prefix}: started_at must be an ISO UTC timestamp")
    elif isinstance(approval, dict):
        approved_at = parse_utc_timestamp(approval.get("approved_at"))
        if approved_at is None or approved_at >= started_at:
            errors.append(f"{prefix}: execution approval must precede started_at")
    if not isinstance(header.get("input_manifest_sha256"), str) or not SHA256_PATTERN.fullmatch(
        header["input_manifest_sha256"]
    ):
        errors.append(f"{prefix}: input_manifest_sha256 must be lowercase SHA-256")
    for field_name in (
        "record_type",
        "execution_id",
        "status",
        "completed_at",
        "processed_count",
        "succeeded_count",
        "failed_count",
        "unresolved_count",
        "result_sha256",
    ):
        if field_name not in summary:
            errors.append(f"{prefix}: terminal summary is missing {field_name!r}")
    if summary.get("record_type") != "summary" or summary.get("status") != "complete":
        errors.append(f"{prefix}: last record must be a complete terminal summary")
    if summary.get("execution_id") != header.get("execution_id"):
        errors.append(f"{prefix}: header and summary execution_id must match")
    completed_at = parse_utc_timestamp(summary.get("completed_at"))
    if completed_at is None:
        errors.append(f"{prefix}: completed_at must be an ISO UTC timestamp")
    elif started_at is not None and completed_at < started_at:
        errors.append(f"{prefix}: completed_at must not precede started_at")
    for field_name in (
        "processed_count",
        "succeeded_count",
        "failed_count",
        "unresolved_count",
    ):
        value = summary.get(field_name)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            errors.append(f"{prefix}: {field_name} must be a non-negative integer")
    if summary.get("unresolved_count") != 0 or summary.get("failed_count") != 0:
        errors.append(f"{prefix}: complete ledger cannot retain failed or unresolved rows")
    if not isinstance(summary.get("result_sha256"), str) or not SHA256_PATTERN.fullmatch(
        summary["result_sha256"]
    ):
        errors.append(f"{prefix}: result_sha256 must be lowercase SHA-256")
    entry_required_fields = {
        "queue_replay": {"message_id", "batch_id", "idempotency_key", "outcome", "at"},
        "migration": {"range_id", "checkpoint", "before_count", "after_count", "outcome", "at"},
        "data_reconciliation": {
            "record_id",
            "expected_owner",
            "observed_owner",
            "disposition",
            "verification",
            "at",
        },
        "money_reconciliation": {
            "operation_id",
            "provider_id",
            "internal_state",
            "provider_state",
            "disposition",
            "verification",
            "at",
        },
    }[obligation_name]
    identity_fields = {
        "queue_replay": ("message_id", "batch_id", "idempotency_key"),
        "migration": ("range_id", "checkpoint"),
        "data_reconciliation": ("record_id", "expected_owner"),
        "money_reconciliation": ("operation_id", "provider_id"),
    }[obligation_name]
    ledger_seen_item_ids: set[tuple[str, ...]] = set()
    shared_seen_item_ids = seen_item_ids if seen_item_ids is not None else set()
    entry_records = records[1:-1]
    input_manifest = [
        {field_name: entry.get(field_name) for field_name in identity_fields}
        for entry in entry_records
    ]
    expected_input_digest = canonical_jsonl_sha256(input_manifest)
    if header.get("input_manifest_sha256") != expected_input_digest:
        errors.append(
            f"{prefix}: input_manifest_sha256 must match canonical item identities"
        )
    expected_result_digest = canonical_jsonl_sha256(entry_records)
    if summary.get("result_sha256") != expected_result_digest:
        errors.append(
            f"{prefix}: result_sha256 must match canonical entry records"
        )
    substantive_entry_count = 0
    successful_entry_count = 0
    previous_entry_at = started_at
    for line_number, entry in enumerate(entry_records, start=2):
        substantive_entry_count += 1
        entry_is_successful = True
        if entry.get("record_type") != "entry":
            errors.append(f"{prefix}: line {line_number} must have record_type 'entry'")
            entry_is_successful = False
            continue
        missing = entry_required_fields - set(entry)
        if missing:
            errors.append(
                f"{prefix}: line {line_number} is missing obligation fields {', '.join(sorted(missing))}"
            )
            entry_is_successful = False
            continue
        for field_name in entry_required_fields - {"before_count", "after_count", "at"}:
            if not is_concrete_value(entry.get(field_name)):
                errors.append(
                    f"{prefix}: line {line_number} field {field_name!r} must be concrete"
                )
                entry_is_successful = False
        if obligation_name == "migration":
            for field_name in ("before_count", "after_count"):
                value = entry.get(field_name)
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    errors.append(
                        f"{prefix}: line {line_number} field {field_name!r} must be a "
                        "non-negative integer"
                    )
                    entry_is_successful = False
        item_identity = tuple(str(entry.get(field_name)) for field_name in identity_fields)
        if item_identity in ledger_seen_item_ids or item_identity in shared_seen_item_ids:
            errors.append(
                f"{prefix}: line {line_number} duplicates operational item identity "
                f"{item_identity!r}"
            )
            entry_is_successful = False
        ledger_seen_item_ids.add(item_identity)
        shared_seen_item_ids.add(item_identity)
        status_value = (
            entry.get("outcome")
            if obligation_name in {"queue_replay", "migration"}
            else entry.get("disposition")
        )
        normalized_status = (
            status_value.strip().lower() if isinstance(status_value, str) else ""
        )
        if normalized_status not in OPERATIONAL_SUCCESS_VALUES[obligation_name]:
            errors.append(
                f"{prefix}: line {line_number} must use an explicit successful "
                f"{('outcome' if obligation_name in {'queue_replay', 'migration'} else 'disposition')} "
                f"from {sorted(OPERATIONAL_SUCCESS_VALUES[obligation_name])}"
            )
            entry_is_successful = False
        entry_at = parse_utc_timestamp(entry.get("at"))
        if entry_at is None:
            errors.append(f"{prefix}: line {line_number} at must be an ISO UTC timestamp")
            entry_is_successful = False
        else:
            if previous_entry_at is not None and entry_at < previous_entry_at:
                errors.append(f"{prefix}: line {line_number} timestamp is out of order")
                entry_is_successful = False
            if completed_at is not None and entry_at > completed_at:
                errors.append(f"{prefix}: line {line_number} occurs after completed_at")
                entry_is_successful = False
            previous_entry_at = entry_at
        if entry_is_successful:
            successful_entry_count += 1

    processed_count = summary.get("processed_count")
    succeeded_count = summary.get("succeeded_count")
    if processed_count != substantive_entry_count:
        errors.append(
            f"{prefix}: processed_count must equal the number of substantive entry records"
        )
    if succeeded_count != successful_entry_count:
        errors.append(
            f"{prefix}: succeeded_count must equal the number of successful entries"
        )
    failed_count = summary.get("failed_count")
    unresolved_count = summary.get("unresolved_count")
    reconciled_counts = (processed_count, succeeded_count, failed_count, unresolved_count)
    if (
        all(isinstance(value, int) and not isinstance(value, bool) for value in reconciled_counts)
        and processed_count != succeeded_count + failed_count + unresolved_count
    ):
        errors.append(f"{prefix}: terminal summary counts do not reconcile")


def parse_candidate_lineage(value: str) -> dict[str, str] | None:
    """Parse an exact candidate/base/head triple from the review contract."""

    parsed: dict[str, str] = {}
    for component in value.split(";"):
        key, separator, component_value = component.strip().partition("=")
        if not separator or key not in {"candidate", "base", "head"}:
            return None
        if key in parsed or not component_value.strip():
            return None
        parsed[key] = component_value.strip()
    return parsed if set(parsed) == {"candidate", "base", "head"} else None


def parse_review_findings(
    review_path: Path,
) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Parse the Findings section fail-closed, including common heading punctuation."""

    findings: dict[str, dict[str, str]] = {}
    parse_errors: list[str] = []
    current_id: str | None = None
    in_findings = False
    found_section = False
    for line_number, line in enumerate(
        review_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if re.match(r"^##\s+Findings\s*$", line):
            in_findings = True
            found_section = True
            current_id = None
            continue
        if in_findings and re.match(r"^##\s+", line):
            in_findings = False
            current_id = None
        if not in_findings:
            continue
        if not line.strip() or re.fullmatch(r"[-*]\s+[Nn]one\.?", line.strip()):
            continue
        if line.startswith("###"):
            heading = re.match(
                r"^###\s+([A-Za-z0-9._/-]+)\s*(?:[—-]|:)\s+\S.*$", line
            )
            if heading is None:
                parse_errors.append(
                    f"line {line_number}: malformed finding heading"
                )
                current_id = None
                continue
            current_id = heading.group(1)
            if current_id in findings:
                parse_errors.append(
                    f"line {line_number}: duplicate finding id {current_id!r}"
                )
            findings.setdefault(current_id, {})
            continue
        field = re.match(r"^- ([^:]+):\s*(.*)$", line)
        if field and current_id is not None:
            field_name = field.group(1).strip()
            if field_name in findings[current_id]:
                parse_errors.append(
                    f"line {line_number}: duplicate finding field {field_name!r}"
                )
            findings[current_id][field_name] = field.group(2).strip()
            continue
        parse_errors.append(
            f"line {line_number}: orphan or unparsed content in Findings section"
        )
    if not found_section:
        parse_errors.append("missing ## Findings section")
    return findings, parse_errors


def parse_finding_id_set(value: str | None) -> set[str] | None:
    """Return a normalized finding-id set, or None for malformed summaries."""

    if value == "none":
        return set()
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9._/-]+(?:,\s*[A-Za-z0-9._/-]+)*", value
    ):
        return None
    return {item.strip() for item in value.split(",")}


def validate_review_file(
    review_path: Path,
    prefix: str,
    candidate_id: str | None,
    errors: list[str],
    expected_lineage: dict[str, str] | None = None,
) -> dict[str, str]:
    """Validate identity, candidate, attestation, and verdict fields in a review."""

    try:
        fields = parse_review_fields(review_path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read UTF-8 review: {error}")
        return {}

    for field_name in REVIEW_REQUIRED_FIELDS:
        value = fields.get(field_name)
        if not value:
            errors.append(f"{prefix}: review is missing required field {field_name!r}")
        elif re.search(r"<[^>]+>", value):
            errors.append(
                f"{prefix}: review field {field_name!r} contains an unresolved placeholder"
            )
    if fields.get("_duplicate_fields"):
        errors.append(
            f"{prefix}: review contains duplicate fields: {fields['_duplicate_fields']}"
        )

    reviewer_kind = fields.get("Reviewer kind")
    if reviewer_kind and reviewer_kind not in REVIEWER_KINDS:
        errors.append(
            f"{prefix}: unknown reviewer kind {reviewer_kind!r}; expected one of "
            f"{', '.join(sorted(REVIEWER_KINDS))}"
        )
    reviewer_relationship = fields.get("Reviewer relationship")
    if reviewer_relationship and reviewer_relationship not in REVIEWER_RELATIONSHIPS:
        errors.append(
            f"{prefix}: unknown reviewer relationship {reviewer_relationship!r}; expected "
            f"one of {', '.join(sorted(REVIEWER_RELATIONSHIPS))}"
        )
    review_type = fields.get("Review type")
    if review_type and review_type not in REVIEW_TYPES:
        errors.append(
            f"{prefix}: unknown review type {review_type!r}; expected one of "
            f"{', '.join(sorted(REVIEW_TYPES))}"
        )

    if parse_utc_timestamp(fields.get("Reviewed at")) is None:
        errors.append(f"{prefix}: Reviewed at must be an ISO UTC timestamp")

    scope = fields.get("Scope", "")
    if scope and scope != "whole-change" and not re.fullmatch(
        r"(?:slice:[A-Za-z0-9._/-]+|slice-batch:[A-Za-z0-9._/-]+(?:,[A-Za-z0-9._/-]+)+)",
        scope,
    ):
        errors.append(
            f"{prefix}: Scope must be whole-change, slice:<id>, or slice-batch:<id>,<id>"
        )
    elif scope.startswith("slice-batch:"):
        batch_ids = [
            item.strip()
            for item in scope.removeprefix("slice-batch:").split(",")
        ]
        if len(batch_ids) > 3:
            errors.append(f"{prefix}: slice-batch review scope is limited to three slices")
        if len(set(batch_ids)) != len(batch_ids):
            errors.append(f"{prefix}: slice-batch review scope cannot repeat a slice id")

    lineage = parse_candidate_lineage(fields.get("Candidate/base/head", ""))
    if lineage is None:
        errors.append(
            f"{prefix}: Candidate/base/head must use "
            "candidate=<id>; base=<id>; head=<id>"
        )
    elif candidate_id and lineage["candidate"] != candidate_id:
        errors.append(
            f"{prefix}: review candidate does not match {candidate_id!r}"
        )
    candidate_matches = bool(
        lineage is not None and (not candidate_id or lineage["candidate"] == candidate_id)
    )
    lineage_matches = bool(
        candidate_matches
        and (
            expected_lineage is None
            or all(lineage.get(key) == expected_lineage.get(key) for key in ("candidate", "base", "head"))
        )
    )
    if lineage is not None and expected_lineage is not None and not lineage_matches:
        errors.append(f"{prefix}: review candidate/base/head does not match current lineage")
    fields["_candidate_matches"] = str(candidate_matches).lower()
    fields["_lineage_matches"] = str(lineage_matches).lower()

    for field_name, allowed_values in REVIEW_VERDICTS.items():
        value = fields.get(field_name)
        if value and value not in allowed_values:
            errors.append(
                f"{prefix}: {field_name} must be one of {', '.join(sorted(allowed_values))}"
            )
        if value == "fail":
            errors.append(f"{prefix}: failing review verdict cannot support this claim")

    for field_name in ("Critical findings", "Blocking findings", "Unresolved findings"):
        value = fields.get(field_name)
        if value and value != "none" and not re.fullmatch(
            r"[A-Za-z0-9._/-]+(?:,\s*[A-Za-z0-9._/-]+)*", value
        ):
            errors.append(
                f"{prefix}: {field_name} must be 'none' or a comma-separated finding-id list"
            )

    try:
        findings, finding_parse_errors = parse_review_findings(review_path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to parse review findings: {error}")
        findings = {}
        finding_parse_errors = ["unable to parse findings"]
    finding_contract_clean = True
    for parse_error in finding_parse_errors:
        errors.append(f"{prefix}: {parse_error}")
        finding_contract_clean = False
    for finding_id, finding in findings.items():
        finding_prefix = f"{prefix}.findings.{finding_id}"
        for field_name in (
            "Severity",
            "Evidence",
            "Consequence",
            "Required disposition",
            "Status",
        ):
            if not is_concrete_value(finding.get(field_name)):
                errors.append(
                    f"{finding_prefix}.{field_name}: must be a concrete non-placeholder value"
                )
                finding_contract_clean = False
        if finding.get("Severity") not in FINDING_SEVERITIES:
            errors.append(f"{finding_prefix}.Severity: unknown severity")
            finding_contract_clean = False
        if finding.get("Status") not in FINDING_STATUSES:
            errors.append(f"{finding_prefix}.Status: unknown finding status")
            finding_contract_clean = False

    critical_body = {
        finding_id
        for finding_id, finding in findings.items()
        if finding.get("Severity") == "Critical"
        and finding.get("Status") in UNRESOLVED_FINDING_STATUSES
    }
    blocking_body = {
        finding_id
        for finding_id, finding in findings.items()
        if finding.get("Status") == "blocking"
    }
    unresolved_body = {
        finding_id
        for finding_id, finding in findings.items()
        if finding.get("Status") in UNRESOLVED_FINDING_STATUSES
    }
    expected_summaries = {
        "Critical findings": critical_body,
        "Blocking findings": blocking_body,
        "Unresolved findings": unresolved_body,
    }
    for field_name, expected_ids in expected_summaries.items():
        recorded_ids = parse_finding_id_set(fields.get(field_name))
        if recorded_ids is None or recorded_ids != expected_ids:
            errors.append(
                f"{prefix}: {field_name} must exactly match structured finding dispositions"
            )
            finding_contract_clean = False
    fields["_finding_contract_clean"] = str(finding_contract_clean).lower()

    attestation = fields.get("Human attestation evidence", "")
    if (
        attestation
        and attestation not in {"pending", "not-required"}
        and not attestation.startswith("attested:")
    ):
        errors.append(
            f"{prefix}: Human attestation evidence must be pending, not-required, "
            "or attested:<provenance>"
        )
    if attestation.startswith("attested:"):
        provenance = attestation.removeprefix("attested:")
        if not re.fullmatch(r"[A-Za-z0-9._/#:@-]+", provenance):
            errors.append(
                f"{prefix}: human attestation must name a structured provenance id or path"
            )
    return fields


def parse_evidence_fields(evidence_path: Path) -> dict[str, str]:
    """Parse the evidence record's Markdown list fields."""

    return parse_review_fields(evidence_path)


def validate_evidence_file(
    evidence_path: Path,
    prefix: str,
    candidate_id: str | None,
    errors: list[str],
    state: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Validate exact candidate provenance and the base evidence record."""

    try:
        fields = parse_evidence_fields(evidence_path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read UTF-8 evidence: {error}")
        return {}
    for field_name in EVIDENCE_REQUIRED_FIELDS:
        value = fields.get(field_name)
        if not value:
            errors.append(f"{prefix}: evidence is missing required field {field_name!r}")
        elif re.search(r"<[^>]+>", value):
            errors.append(
                f"{prefix}: evidence field {field_name!r} contains an unresolved placeholder"
            )
    if fields.get("_duplicate_fields"):
        errors.append(
            f"{prefix}: evidence contains duplicate fields: {fields['_duplicate_fields']}"
        )
    evidence_candidate = fields.get("Candidate")
    candidate_matches = bool(
        isinstance(evidence_candidate, str)
        and (not candidate_id or evidence_candidate == candidate_id)
    )
    if candidate_id and evidence_candidate and evidence_candidate != candidate_id:
        errors.append(f"{prefix}: evidence candidate does not match {candidate_id!r}")
    fields["_candidate_matches"] = str(candidate_matches).lower()
    level = fields.get("Evidence level")
    if level and level not in EVIDENCE_LEVELS:
        errors.append(
            f"{prefix}: Evidence level must be one of {', '.join(sorted(EVIDENCE_LEVELS))}"
        )
    if parse_utc_timestamp(fields.get("Observed at")) is None:
        errors.append(f"{prefix}: Observed at must be an ISO UTC timestamp")
    observed_at = parse_utc_timestamp(fields.get("Observed at"))
    if isinstance(state, dict) and observed_at is not None:
        created_at = parse_utc_timestamp(state.get("created_at"))
        updated_at = parse_utc_timestamp(state.get("updated_at"))
        if created_at is not None and observed_at < created_at:
            errors.append(f"{prefix}: Observed at cannot precede workflow creation")
        if updated_at is not None and observed_at > updated_at:
            errors.append(f"{prefix}: Observed at cannot be later than state updated_at")
    outcome = fields.get("Outcome")
    if outcome and outcome not in {"pass", "contained", "observed"}:
        errors.append(f"{prefix}: Outcome must be pass, contained, or observed")
    source = fields.get("Command or source", "").strip().lower()
    if not is_concrete_value(fields.get("Command or source")) or source in {
        "test fixture",
        "self assertion",
        "uncorroborated self assertion",
    }:
        errors.append(f"{prefix}: Command or source must name reproducible proof")
    if level in {"E1", "E2", "E3", "E4"}:
        for field_name in EVIDENCE_COMMON_DETAIL_FIELDS:
            if not is_concrete_value(fields.get(field_name)):
                errors.append(
                    f"{prefix}: {level} evidence field {field_name!r} must be concrete"
                )
    if level in {"E2", "E3", "E4"}:
        for field_name in E2_DETAIL_FIELDS:
            if not is_concrete_value(fields.get(field_name)):
                errors.append(
                    f"{prefix}: {level} evidence field {field_name!r} must be concrete"
                )
    if level in {"E3", "E4"}:
        for field_name in E3_DETAIL_FIELDS:
            if not is_concrete_value(fields.get(field_name)):
                errors.append(
                    f"{prefix}: {level} evidence field {field_name!r} must be concrete"
                )
    if level == "E4":
        for field_name in E4_REQUIRED_FIELDS:
            value = fields.get(field_name)
            if not is_concrete_value(value):
                errors.append(
                    f"{prefix}: E4 evidence field {field_name!r} must be concrete"
                )
        observation_window = parse_observation_window(fields.get("Observation window"))
        if observation_window is None:
            errors.append(
                f"{prefix}: Observation window must use start=<UTC>; end=<UTC> with end after start"
            )
        else:
            window_start, window_end = observation_window
            action_at = parse_utc_timestamp(fields.get("Action at"))
            if action_at is None:
                errors.append(f"{prefix}: Action at must be an ISO UTC timestamp")
            elif action_at > window_start:
                errors.append(
                    f"{prefix}: Action at must be at or before the observation-window start"
                )
            if observed_at is not None and observed_at < window_end:
                errors.append(
                    f"{prefix}: Observed at must be at or after the observation-window end"
                )
            if isinstance(state, dict):
                created_at = parse_utc_timestamp(state.get("created_at"))
                updated_at = parse_utc_timestamp(state.get("updated_at"))
                if action_at is not None and created_at is not None and action_at < created_at:
                    errors.append(f"{prefix}: Action at cannot precede workflow creation")
                if updated_at is not None and window_end > updated_at:
                    errors.append(
                        f"{prefix}: observation-window end cannot be later than state updated_at"
                    )
        for optional_control in ("Action", "Break-glass authorization"):
            if optional_control in fields and not is_concrete_value(fields.get(optional_control)):
                errors.append(f"{prefix}: {optional_control} must be concrete when present")
    return fields


def review_is_clean_whole_change(
    metadata: dict[str, str],
    candidate_id: str | None,
    *,
    require_release_ready: bool,
    expected_lineage: dict[str, str] | None = None,
) -> bool:
    """Return whether review metadata can support an integrated release claim."""

    lineage = parse_candidate_lineage(metadata.get("Candidate/base/head", ""))
    return bool(
        lineage
        and candidate_id
        and lineage["candidate"] == candidate_id
        and metadata.get("_candidate_matches") == "true"
        and metadata.get("_finding_contract_clean") == "true"
        and (
            expected_lineage is None
            or metadata.get("_lineage_matches") == "true"
        )
        and metadata.get("Scope") == "whole-change"
        and metadata.get("Review type") in {"engineering", "release"}
        and metadata.get("Reviewer relationship") == "non-implementer"
        and metadata.get("Spec compliance") == "pass"
        and metadata.get("Engineering quality") == "pass"
        and (
            metadata.get("Release readiness") == "pass"
            if require_release_ready
            else metadata.get("Release readiness") in {"pass", "not in scope"}
        )
        and metadata.get("Critical findings") == "none"
        and metadata.get("Blocking findings") == "none"
        and metadata.get("Unresolved findings") == "none"
    )


def review_is_clean_slice(
    metadata: dict[str, str],
    candidate_id: str | None,
    slice_id: str,
    *,
    require_independent: bool = False,
) -> bool:
    """Return whether review metadata can support one completed slice."""

    lineage = parse_candidate_lineage(metadata.get("Candidate/base/head", ""))
    return bool(
        lineage
        and candidate_id
        and lineage["candidate"] == candidate_id
        and metadata.get("_candidate_matches") == "true"
        and (
            metadata.get("Scope") == f"slice:{slice_id}"
            or (
                metadata.get("Scope", "").startswith("slice-batch:")
                and slice_id
                in {
                    item.strip()
                    for item in metadata.get("Scope", "").removeprefix("slice-batch:").split(",")
                }
            )
        )
        and metadata.get("Review type") in {"engineering", "security", "maintainability"}
        and metadata.get("Reviewer relationship")
        in ({"non-implementer"} if require_independent else {"non-implementer", "controller"})
        and (
            metadata.get("Reviewer kind")
            in {"independent-agent", "specialist-human", "accountable-human"}
            if require_independent
            else metadata.get("Reviewer kind") in REVIEWER_KINDS
        )
        and metadata.get("Spec compliance") == "pass"
        and metadata.get("Engineering quality") == "pass"
        and metadata.get("Critical findings") == "none"
        and metadata.get("Blocking findings") == "none"
        and metadata.get("Unresolved findings") == "none"
        and metadata.get("_finding_contract_clean") == "true"
    )


def evidence_level_at_least(metadata: dict[str, str], minimum: str) -> bool:
    """Compare evidence tiers using their ordinal contract."""

    order = {f"E{number}": number for number in range(5)}
    level = metadata.get("Evidence level")
    return bool(level in order and order[level] >= order[minimum])


def workflow_requires_restart_artifacts(state: dict[str, Any]) -> bool:
    """Return whether the workflow has crossed a boundary that needs a handoff."""

    if state.get("release_state") in {
        "contained",
        "local-candidate",
        "release-candidate",
        "staged",
        "deployed",
        "production-observed",
    }:
        return True
    if state.get("active_mode") == "incident":
        return True
    phases = state.get("phases")
    if isinstance(phases, dict):
        for phase in phases.values():
            if isinstance(phase, dict) and phase.get("status") in {
                "implementing",
                "blocked",
                "invalidated",
                "verified",
                "complete",
            }:
                return True
    slices = state.get("slices")
    if isinstance(slices, list):
        for slice_state in slices:
            if isinstance(slice_state, dict) and slice_state.get("status") in {
                "implementing",
                "review-pending",
                "blocked",
                "invalidated",
                "verified",
                "complete",
            }:
                return True
    return False


def validate_handoff_file(
    handoff_path: Path,
    state: dict[str, Any],
    prefix: str,
    errors: list[str],
) -> None:
    """Require a checkpoint that matches current state and candidate identity."""

    try:
        fields = parse_review_fields(handoff_path)
    except (UnicodeDecodeError, OSError) as error:
        errors.append(f"{prefix}: unable to read UTF-8 handoff: {error}")
        return
    duplicate_fields = fields.get("_duplicate_fields", "")
    if duplicate_fields:
        errors.append(
            f"{prefix}: duplicate handoff fields are ambiguous: {duplicate_fields}"
        )
    for field_name in HANDOFF_REQUIRED_FIELDS:
        value = fields.get(field_name)
        if not is_concrete_value(value):
            errors.append(f"{prefix}: handoff field {field_name!r} must be current and concrete")
    if fields.get("Updated at") != state.get("updated_at"):
        errors.append(f"{prefix}: Updated at must exactly match factory-state.json updated_at")
    if fields.get("Release state") != state.get("release_state"):
        errors.append(f"{prefix}: Release state must exactly match factory-state.json")
    route = fields.get("Route and current phase/slice", "").lower()
    if str(state.get("lane", "")).lower() not in route or str(
        state.get("active_mode", "")
    ).lower() not in route:
        errors.append(f"{prefix}: route must name the current lane and active mode")
    envelope = state.get("approval_envelope")
    if isinstance(envelope, dict) and str(envelope.get("version")) not in fields.get(
        "Approval envelope/version", ""
    ):
        errors.append(f"{prefix}: approval-envelope version does not match current state")

    handoff_lineage = parse_candidate_lineage(fields.get("Candidate/base/head", ""))
    phases = state.get("phases")
    execution = phases.get("execution") if isinstance(phases, dict) else None
    current_candidate = execution.get("candidate_id") if isinstance(execution, dict) else None
    if current_candidate:
        if handoff_lineage is None or handoff_lineage.get("candidate") != current_candidate:
            errors.append(f"{prefix}: candidate lineage must match the execution candidate")
    expected_lineage = state.get("candidate_lineage")
    if (
        isinstance(expected_lineage, dict)
        and all(is_concrete_value(expected_lineage.get(key)) for key in ("candidate", "base", "head"))
        and handoff_lineage != expected_lineage
    ):
        errors.append(f"{prefix}: candidate/base/head must match current state lineage")


def human_attestation_approval_time(
    state: dict[str, Any],
    workflow_directory: Path,
    metadata: dict[str, str],
    review_reference: str,
) -> datetime | None:
    """Return the immutable attestation time when a human review is correctly bound."""

    attestation = metadata.get("Human attestation evidence", "")
    if not attestation.startswith("attested:"):
        return None
    approval_id = attestation.removeprefix("attested:")
    approvals = state.get("approvals")
    approval = approvals.get(approval_id) if isinstance(approvals, dict) else None
    if not isinstance(approval, dict):
        return None
    scope = approval.get("scope")
    if not isinstance(scope, list) or "human_diff_review" not in scope:
        return None
    if not is_concrete_value(approval.get("approved_by")) or not is_concrete_value(
        approval.get("evidence")
    ):
        return None
    approved_at = parse_utc_timestamp(approval.get("approved_at"))
    reviewed_at = parse_utc_timestamp(metadata.get("Reviewed at"))
    if approved_at is None or reviewed_at is None or approved_at <= reviewed_at:
        return None
    artifacts = approval.get("artifacts")
    if not isinstance(artifacts, list):
        return None
    binding = next(
        (
            artifact
            for artifact in artifacts
            if isinstance(artifact, dict) and artifact.get("path") == review_reference
        ),
        None,
    )
    if not isinstance(binding, dict):
        return None
    try:
        review_path = workflow_directory / review_reference
        return approved_at if file_sha256(review_path) == binding.get("sha256") else None
    except OSError:
        return None


def human_attestation_is_bound(
    state: dict[str, Any],
    workflow_directory: Path,
    metadata: dict[str, str],
    review_reference: str,
) -> bool:
    """Return whether a human review is immutably attested after it occurred."""

    return human_attestation_approval_time(
        state, workflow_directory, metadata, review_reference
    ) is not None


def envelope_approval_time(state: dict[str, Any]) -> datetime | None:
    """Return the approval time for the exact current authority envelope."""

    envelope = state.get("approval_envelope")
    approvals = state.get("approvals")
    if not isinstance(envelope, dict) or not isinstance(approvals, dict):
        return None
    approval = approvals.get(envelope.get("approval_id"))
    if not isinstance(approval, dict):
        return None
    return parse_utc_timestamp(approval.get("approved_at"))


def validate_workflow_paths(
    state_path: Path, state: dict[str, Any], errors: list[str]
) -> None:
    """Validate locators, immutable approvals, proof contents, reviews, and release gates."""

    workflow_directory = state_path.parent
    validated_artifact_contracts: set[tuple[str, str]] = set()
    integrated_review_metadata: list[dict[str, str]] = []
    phase_evidence_metadata: dict[str, list[dict[str, str]]] = {}
    slice_release_review_results: list[tuple[str, bool]] = []
    phases = state.get("phases")
    expected_lineage = state.get("candidate_lineage")
    if not (
        isinstance(expected_lineage, dict)
        and all(is_concrete_value(expected_lineage.get(key)) for key in ("candidate", "base", "head"))
    ):
        expected_lineage = None
    versioned_phase_artifacts = {
        phase.get("artifact")
        for phase_name, phase in (phases.items() if isinstance(phases, dict) else [])
        if phase_name in {"product", "architecture", "program_design", "slice_plan", "release"}
        and isinstance(phase, dict)
        and isinstance(phase.get("artifact"), str)
    }

    approvals = state.get("approvals")
    if isinstance(approvals, dict):
        live_approval_ids = current_approval_ids(state)
        for approval_id, approval in approvals.items():
            if not isinstance(approval, dict):
                continue
            # Approval records are append-only. Only approvals currently bound by
            # state are re-hashed against mutable canonical paths; historical
            # versions remain structurally auditable through their stored digest.
            if approval_id not in live_approval_ids:
                continue
            artifacts = approval.get("artifacts")
            if not isinstance(artifacts, list):
                continue
            for index, artifact in enumerate(artifacts):
                if not isinstance(artifact, dict):
                    continue
                reference = artifact.get("path")
                if not isinstance(reference, str) or not reference:
                    continue
                prefix = f"approvals.{approval_id}.artifacts[{index}]"
                artifact_path = resolve_workflow_reference(
                    workflow_directory, reference, f"{prefix}.path", errors
                )
                if artifact_path is None:
                    continue
                try:
                    actual_digest = file_sha256(artifact_path)
                except OSError as error:
                    errors.append(f"{prefix}.path: unable to hash artifact: {error}")
                    continue
                if actual_digest != artifact.get("sha256"):
                    errors.append(
                        f"{prefix}.sha256: approval digest does not match current artifact content"
                    )
                if reference in versioned_phase_artifacts:
                    try:
                        artifact_fields = parse_review_fields(artifact_path)
                    except (UnicodeDecodeError, OSError) as error:
                        errors.append(f"{prefix}.version: unable to read artifact header: {error}")
                        continue
                    actual_version = normalize_artifact_version(
                        artifact_fields.get("Artifact version")
                    )
                    approved_version = normalize_artifact_version(artifact.get("version"))
                    if actual_version is None:
                        errors.append(
                            f"{prefix}.version: current phase artifact must declare '- Artifact version: <integer>'"
                        )
                    elif actual_version != approved_version:
                        errors.append(
                            f"{prefix}.version: approval semantic version does not match artifact header"
                        )

    history = state.get("history")
    if isinstance(history, list):
        for index, event in enumerate(history):
            if not isinstance(event, dict):
                continue
            event_name = event.get("event")
            if event_name in {"scope_revalidated", "blocker_resolved"}:
                reference = event.get("resolution_evidence")
                if not isinstance(reference, str) or not reference:
                    continue
                resolution_path = resolve_workflow_reference(
                    workflow_directory,
                    reference,
                    f"history[{index}].resolution_evidence",
                    errors,
                )
                if resolution_path is not None:
                    validate_nonempty_control_artifact(
                        resolution_path,
                        f"history[{index}].resolution_evidence",
                        errors,
                    )
                    if event_name == "scope_revalidated":
                        validate_resolution_evidence(
                            resolution_path,
                            state,
                            event,
                            workflow_directory,
                            f"history[{index}].resolution_evidence",
                            errors,
                        )
            if event_name == "scope_invalidated":
                preservation = event.get("preservation_evidence")
                if not isinstance(preservation, dict):
                    continue
                for scope_id, reference in preservation.items():
                    if not isinstance(scope_id, str) or not isinstance(reference, str):
                        continue
                    preservation_path = resolve_workflow_reference(
                        workflow_directory,
                        reference,
                        f"history[{index}].preservation_evidence.{scope_id}",
                        errors,
                    )
                    if preservation_path is not None:
                        validate_nonempty_control_artifact(
                            preservation_path,
                            f"history[{index}].preservation_evidence.{scope_id}",
                            errors,
                        )
                        validate_preservation_evidence(
                            preservation_path,
                            scope_id,
                            state,
                            event,
                            workflow_directory,
                            f"history[{index}].preservation_evidence.{scope_id}",
                            errors,
                        )

    if isinstance(phases, dict):
        incident_record = state.get("incident_record")
        if isinstance(incident_record, str) and incident_record:
            incident_path = resolve_workflow_reference(
                workflow_directory,
                incident_record,
                "incident_record",
                errors,
                must_exist=True,
            )
            if incident_path is not None:
                validate_incident_record_file(
                    incident_path, state, "incident_record", errors
                )
                validated_artifact_contracts.add((incident_record, "incident"))
        if state.get("lane") == "incident":
            architecture = phases.get("architecture")
            if isinstance(architecture, dict):
                artifact = architecture.get("artifact")
                if not isinstance(artifact, str) or not INCIDENT_ARTIFACT_PATTERN.fullmatch(
                    artifact
                ):
                    errors.append(
                        "phases.architecture.artifact: Incident workflow requires "
                        "investigations/incident-<UTC timestamp>.md"
                    )
            incident_paths = {
                "product": "00-brief.md",
                "program_design": "slices/mitigation.md",
                "slice_plan": "slices/mitigation.md",
                "execution": "slices/mitigation.md",
                "release": "05-release.md",
            }
            for phase_name, expected_path in incident_paths.items():
                phase = phases.get(phase_name)
                if isinstance(phase, dict) and phase.get("artifact") != expected_path:
                    errors.append(
                        f"phases.{phase_name}.artifact: Incident workflow requires "
                        f"{expected_path!r}"
                    )

        if workflow_requires_restart_artifacts(state):
            required_artifacts = ["00-brief.md", "handoff.md"]
            if state.get("lane") == "standard":
                required_artifacts.append("combined-plan.md")
            if state.get("lane") == "incident":
                incident_record = state.get("incident_record")
                required_artifacts.extend(
                    [
                        path
                        for path in (
                            incident_record,
                            "slices/mitigation.md",
                            "05-release.md",
                        )
                        if isinstance(path, str)
                    ]
                )
            for reference in dict.fromkeys(required_artifacts):
                required_path = resolve_workflow_reference(
                    workflow_directory,
                    reference,
                    f"required_artifacts.{reference}",
                    errors,
                )
                if reference == "handoff.md" and required_path is not None:
                    validate_handoff_file(
                        required_path,
                        state,
                        "required_artifacts.handoff.md",
                        errors,
                    )
                elif reference == "00-brief.md" and required_path is not None:
                    validate_brief_file(
                        required_path,
                        state,
                        "required_artifacts.00-brief.md",
                        errors,
                    )
                    validated_artifact_contracts.add((reference, "brief"))
                elif (
                    reference == "combined-plan.md"
                    and required_path is not None
                    and state.get("lane") == "standard"
                ):
                    validate_artifact_identity(
                        required_path,
                        state,
                        "required_artifacts.combined-plan.md",
                        errors,
                    )
                    validate_required_sections(
                        required_path,
                        "required_artifacts.combined-plan.md",
                        STANDARD_PLAN_REQUIRED_SECTIONS,
                        errors,
                    )
                    validated_artifact_contracts.add((reference, "standard-plan"))
                elif (
                    reference == "slices/mitigation.md"
                    and required_path is not None
                    and state.get("lane") == "incident"
                ):
                    validate_artifact_identity(
                        required_path,
                        state,
                        "required_artifacts.slices/mitigation.md",
                        errors,
                    )
                    validate_concrete_artifact_fields(
                        required_path,
                        "required_artifacts.slices/mitigation.md",
                        INCIDENT_MITIGATION_REQUIRED_FIELDS,
                        errors,
                    )
                    validated_artifact_contracts.add((reference, "mitigation"))
                elif (
                    reference == "05-release.md"
                    and required_path is not None
                    and state.get("lane") == "incident"
                ):
                    validate_artifact_identity(
                        required_path,
                        state,
                        "required_artifacts.05-release.md",
                        errors,
                    )
                    validate_required_sections(
                        required_path,
                        "required_artifacts.05-release.md",
                        PHASE_REQUIRED_SECTIONS["release"],
                        errors,
                    )
                    validate_phase_content_contract(
                        required_path,
                        "release",
                        "required_artifacts.05-release.md",
                        errors,
                    )
                    validated_artifact_contracts.add((reference, "release"))

        for phase_name in PHASE_NAMES:
            phase = phases.get(phase_name)
            if not isinstance(phase, dict):
                continue
            prefix = f"phases.{phase_name}"
            status = phase.get("status")
            artifact = phase.get("artifact")
            artifact_path: Path | None = None
            if isinstance(artifact, str) and artifact:
                artifact_path = resolve_workflow_reference(
                    workflow_directory,
                    artifact,
                    f"{prefix}.artifact",
                    errors,
                    allow_directory=artifact.endswith("/"),
                    must_exist=status
                    in {
                        "proposed",
                        "approved",
                        "implementing",
                        "verified",
                        "complete",
                        "invalidated",
                    },
                )
            if (
                artifact_path is not None
                and artifact_path.is_file()
                and isinstance(artifact, str)
            ):
                contract_prefix = f"{prefix}.artifact"
                if state.get("lane") == "full" and phase_name in PHASE_REQUIRED_SECTIONS:
                    contract_key = (artifact, phase_name)
                    if contract_key not in validated_artifact_contracts:
                        validate_artifact_identity(
                            artifact_path, state, contract_prefix, errors
                        )
                        validate_required_sections(
                            artifact_path,
                            contract_prefix,
                            PHASE_REQUIRED_SECTIONS[phase_name],
                            errors,
                        )
                        validate_phase_content_contract(
                            artifact_path,
                            phase_name,
                            contract_prefix,
                            errors,
                        )
                        validated_artifact_contracts.add(contract_key)
                elif state.get("lane") == "full" and phase_name == "slice_plan":
                    contract_key = (artifact, "slice-plan")
                    if contract_key not in validated_artifact_contracts:
                        validate_slice_plan_file(
                            artifact_path, state, contract_prefix, errors
                        )
                        validated_artifact_contracts.add(contract_key)
                elif (
                    state.get("lane") == "standard"
                    and artifact == "combined-plan.md"
                    and (artifact, "standard-plan") not in validated_artifact_contracts
                ):
                    validate_artifact_identity(
                        artifact_path, state, contract_prefix, errors
                    )
                    validate_required_sections(
                        artifact_path,
                        contract_prefix,
                        STANDARD_PLAN_REQUIRED_SECTIONS,
                        errors,
                    )
                    validated_artifact_contracts.add((artifact, "standard-plan"))

            candidate_id = phase.get("candidate_id")
            candidate = candidate_id if isinstance(candidate_id, str) else None
            evidence_metadata: list[dict[str, str]] = []
            evidence = phase.get("evidence")
            if isinstance(evidence, list):
                for index, reference in enumerate(evidence):
                    if not isinstance(reference, str) or not reference:
                        continue
                    evidence_prefix = f"{prefix}.evidence[{index}]"
                    evidence_path = resolve_workflow_reference(
                        workflow_directory, reference, evidence_prefix, errors
                    )
                    if evidence_path is not None:
                        evidence_metadata.append(
                            validate_evidence_file(
                                evidence_path,
                                evidence_prefix,
                                candidate,
                                errors,
                                state,
                            )
                        )
            phase_evidence_metadata[phase_name] = evidence_metadata

            review_metadata: list[dict[str, str]] = []
            review_ids = phase.get("review_ids")
            if isinstance(review_ids, list):
                for index, reference in enumerate(review_ids):
                    if not isinstance(reference, str) or not reference:
                        continue
                    review_prefix = f"{prefix}.review_ids[{index}]"
                    review_path = resolve_workflow_reference(
                        workflow_directory, reference, review_prefix, errors
                    )
                    if review_path is not None:
                        metadata = validate_review_file(
                            review_path,
                            review_prefix,
                            candidate,
                            errors,
                            expected_lineage=(
                                expected_lineage
                                if phase_name in {"execution", "release"}
                                else None
                            ),
                        )
                        metadata["_reference"] = reference
                        review_metadata.append(metadata)
            if phase_name in {"execution", "release"}:
                integrated_review_metadata.extend(review_metadata)

            if phase_name == "execution" and status in {"verified", "complete"}:
                if not any(
                    metadata.get("_candidate_matches") == "true"
                    and metadata.get("Outcome") == "pass"
                    and evidence_level_at_least(metadata, "E2")
                    for metadata in evidence_metadata
                ):
                    errors.append(
                        f"{prefix}.evidence: {status} execution requires "
                        "candidate-matched E2+ evidence"
                    )
            if phase_name == "execution" and status == "complete" and not any(
                review_is_clean_whole_change(
                    metadata,
                    candidate,
                    require_release_ready=False,
                    expected_lineage=expected_lineage,
                )
                for metadata in review_metadata
            ):
                errors.append(
                    "phases.execution.review_ids: complete execution requires a clean "
                    "candidate-matched whole-change engineering review"
                )

        if state.get("lane") in {"standard", "full"}:
            slice_plan = phases.get("slice_plan")
            plan_reference = (
                slice_plan.get("artifact") if isinstance(slice_plan, dict) else None
            )
            approved_slice_ids: set[str] = set()
            if isinstance(plan_reference, str):
                plan_path = workflow_directory / plan_reference
                if plan_path.is_file() and not plan_path.is_symlink():
                    try:
                        approved_slice_ids = parse_approved_slice_ids(plan_path)
                    except (UnicodeDecodeError, OSError) as error:
                        errors.append(
                            f"phases.slice_plan.artifact: unable to read approved "
                            f"slice ids: {error}"
                        )
            slices = state.get("slices")
            for index, slice_state in enumerate(
                slices if isinstance(slices, list) else []
            ):
                if not isinstance(slice_state, dict) or slice_state.get("status") not in {
                    "implementing",
                    "review-pending",
                    "verified",
                    "complete",
                }:
                    continue
                slice_id = slice_state.get("id")
                if not isinstance(slice_id, str) or slice_id not in approved_slice_ids:
                    errors.append(
                        f"slices[{index}].id: active slice must appear by stable id in "
                        "the current hash-approved Slice Plan"
                    )

    obligations = state.get("operational_obligations")
    if isinstance(obligations, dict):
        control_texts: list[str] = []
        control_references: list[str] = []
        if isinstance(phases, dict) and isinstance(phases.get("release"), dict):
            release_reference = phases["release"].get("artifact")
            if isinstance(release_reference, str):
                control_references.append(release_reference)
        incident_reference = state.get("incident_record")
        if isinstance(incident_reference, str):
            control_references.append(incident_reference)
        for reference in dict.fromkeys(control_references):
            path = workflow_directory / reference
            if path.is_file() and not path.is_symlink():
                try:
                    control_texts.append(path.read_text(encoding="utf-8"))
                except (UnicodeDecodeError, OSError) as error:
                    errors.append(
                        f"operational_obligations: unable to read control artifact {reference!r}: {error}"
                    )
        blockers = state.get("active_blockers")
        blocker_scope = {
            scope_id
            for blocker in (blockers if isinstance(blockers, list) else [])
            if isinstance(blocker, dict) and isinstance(blocker.get("scope"), list)
            for scope_id in blocker["scope"]
            if isinstance(scope_id, str)
        }
        operational_item_ids = {
            name: set() for name in OPERATIONAL_OBLIGATION_NAMES
        }
        for name in OPERATIONAL_OBLIGATION_NAMES:
            obligation = obligations.get(name)
            if not isinstance(obligation, dict):
                continue
            status = obligation.get("status")
            ledger_paths = obligation.get("ledger_paths")
            if status == "blocked" and not {name, "release"}.intersection(blocker_scope):
                errors.append(
                    f"operational_obligations.{name}.status: blocked obligation requires "
                    "an active blocker scoped to the obligation or release"
                )
            if status != "complete" or not isinstance(ledger_paths, list):
                continue
            for index, reference in enumerate(ledger_paths):
                if not isinstance(reference, str) or not reference:
                    continue
                ledger_path = resolve_workflow_reference(
                    workflow_directory,
                    reference,
                    f"operational_obligations.{name}.ledger_paths[{index}]",
                    errors,
                )
                if ledger_path is not None:
                    candidate_id = None
                    if isinstance(phases, dict) and isinstance(
                        phases.get("execution"), dict
                    ):
                        raw_candidate = phases["execution"].get("candidate_id")
                        candidate_id = raw_candidate if isinstance(raw_candidate, str) else None
                    validate_operational_ledger(
                        ledger_path,
                        name,
                        candidate_id,
                        state,
                        f"operational_obligations.{name}.ledger_paths[{index}]",
                        errors,
                        operational_item_ids[name],
                    )
                if ledger_path is not None and not any(
                    reference in control_text for control_text in control_texts
                ):
                    errors.append(
                        f"operational_obligations.{name}.ledger_paths[{index}]: ledger "
                        "must be linked from the release or incident control artifact"
                    )

    slices = state.get("slices")
    if isinstance(slices, list):
        for index, slice_state in enumerate(slices):
            if not isinstance(slice_state, dict):
                continue
            prefix = f"slices[{index}]"
            status = slice_state.get("status")
            artifact = slice_state.get("artifact")
            if isinstance(artifact, str) and artifact:
                resolve_workflow_reference(
                    workflow_directory,
                    artifact,
                    f"{prefix}.artifact",
                    errors,
                    must_exist=status
                    in {"implementing", "review-pending", "verified", "complete", "invalidated"},
                )
            candidate_id = slice_state.get("candidate_id")
            candidate = candidate_id if isinstance(candidate_id, str) else None
            evidence_metadata: list[dict[str, str]] = []
            evidence = slice_state.get("evidence")
            if isinstance(evidence, list):
                for evidence_index, reference in enumerate(evidence):
                    if not isinstance(reference, str) or not reference:
                        continue
                    evidence_prefix = f"{prefix}.evidence[{evidence_index}]"
                    evidence_path = resolve_workflow_reference(
                        workflow_directory, reference, evidence_prefix, errors
                    )
                    if evidence_path is not None:
                        evidence_metadata.append(
                            validate_evidence_file(
                                evidence_path,
                                evidence_prefix,
                                candidate,
                                errors,
                                state,
                            )
                        )
            if status in {"review-pending", "verified", "complete"} and not any(
                metadata.get("_candidate_matches") == "true"
                and metadata.get("Outcome") == "pass"
                and evidence_level_at_least(metadata, "E1")
                for metadata in evidence_metadata
            ):
                errors.append(
                    f"{prefix}.evidence: {status} slice requires candidate-matched E1+ evidence"
                )

            review_metadata: list[dict[str, str]] = []
            review_ids = slice_state.get("review_ids")
            if isinstance(review_ids, list):
                for review_index, reference in enumerate(review_ids):
                    if not isinstance(reference, str) or not reference:
                        continue
                    review_prefix = f"{prefix}.review_ids[{review_index}]"
                    review_path = resolve_workflow_reference(
                        workflow_directory, reference, review_prefix, errors
                    )
                    if review_path is not None:
                        metadata = validate_review_file(
                            review_path, review_prefix, candidate, errors
                        )
                        metadata["_reference"] = reference
                        review_metadata.append(metadata)
            slice_id = slice_state.get("id")
            if status in {"verified", "complete"} and isinstance(slice_id, str):
                slice_release_review_results.append(
                    (
                        slice_id,
                        any(
                            review_is_clean_slice(metadata, candidate, slice_id)
                            if state.get("lane") not in {"full", "incident"}
                            and state.get("active_mode") != "incident"
                            else review_is_clean_slice(
                                metadata,
                                candidate,
                                slice_id,
                                require_independent=True,
                            )
                            for metadata in review_metadata
                        ),
                    )
                )
            if (
                status == "complete"
                and isinstance(slice_id, str)
                and not any(
                    review_is_clean_slice(
                        metadata,
                        candidate,
                        slice_id,
                        require_independent=(
                            state.get("lane") in {"full", "incident"}
                            or state.get("active_mode") == "incident"
                        ),
                    )
                    for metadata in review_metadata
                )
            ):
                errors.append(
                    f"{prefix}.review_ids: complete slice requires a clean "
                    "candidate-matched engineering review"
                )

    release_state = state.get("release_state")
    execution_candidate: str | None = None
    if isinstance(phases, dict) and isinstance(phases.get("execution"), dict):
        raw_candidate = phases["execution"].get("candidate_id")
        execution_candidate = raw_candidate if isinstance(raw_candidate, str) else None

    release_claim_states = {
        "release-candidate",
        "staged",
        "deployed",
        "production-observed",
    }
    clean_integrated_reviews = [
        metadata
        for metadata in integrated_review_metadata
        if review_is_clean_whole_change(
            metadata,
            execution_candidate,
            require_release_ready=True,
            expected_lineage=expected_lineage,
        )
    ]
    unresolved_current_reviews = [
        metadata
        for metadata in integrated_review_metadata
        if metadata.get("_candidate_matches") == "true"
        and metadata.get("Scope") == "whole-change"
        and not review_is_clean_whole_change(
            metadata,
            execution_candidate,
            require_release_ready=True,
            expected_lineage=expected_lineage,
        )
    ]
    if release_state in release_claim_states and unresolved_current_reviews:
        errors.append(
            f"release_state: {release_state!r} cannot ignore a referenced candidate-matched "
            "whole-change review with blocking or unresolved findings"
        )
    independent_kinds = {
        "independent-agent",
        "specialist-human",
        "accountable-human",
    }
    candidate_freeze_times = [
        observed_at
        for metadata in phase_evidence_metadata.get("execution", [])
        if metadata.get("_candidate_matches") == "true"
        and metadata.get("Outcome") == "pass"
        and evidence_level_at_least(metadata, "E2")
        and (observed_at := parse_utc_timestamp(metadata.get("Observed at"))) is not None
    ]
    candidate_freeze_at = max(candidate_freeze_times, default=None)
    final_candidate_reviews = [
        metadata
        for metadata in clean_integrated_reviews
        if candidate_freeze_at is None
        or (
            (reviewed_at := parse_utc_timestamp(metadata.get("Reviewed at"))) is not None
            and reviewed_at >= candidate_freeze_at
        )
    ]
    if release_state in release_claim_states and not any(
        metadata.get("Reviewer kind") in independent_kinds
        for metadata in final_candidate_reviews
    ):
        errors.append(
            f"release_state: {release_state!r} requires a passing candidate-matched "
            "independent whole-change engineering/release review after candidate "
            "freeze with no unresolved findings"
        )

    if release_state in release_claim_states:
        minimum_evidence = (
            "E3"
            if state.get("lane") in {"full", "incident"}
            or state.get("active_mode") == "incident"
            else "E2"
        )
        integrated_evidence = phase_evidence_metadata.get(
            "execution", []
        ) + phase_evidence_metadata.get("release", [])
        if not any(
            metadata.get("_candidate_matches") == "true"
            and metadata.get("Outcome") == "pass"
            and evidence_level_at_least(metadata, minimum_evidence)
            for metadata in integrated_evidence
        ):
            errors.append(
                f"release_state: {release_state!r} requires candidate-matched "
                f"{minimum_evidence}+ integrated evidence with Outcome: pass"
            )
        unclean_slices = [
            slice_id for slice_id, is_clean in slice_release_review_results if not is_clean
        ]
        if unclean_slices:
            errors.append(
                f"release_state: {release_state!r} requires clean structured reviews "
                f"for every verified slice; missing for {', '.join(unclean_slices)}"
            )

    attested_human_reviews = [
        metadata
        for metadata in (
            final_candidate_reviews
            if release_state in release_claim_states
            else clean_integrated_reviews
        )
        if (
            metadata.get("Reviewer kind") == "accountable-human"
            and metadata.get("Reviewer relationship") == "non-implementer"
            and isinstance(metadata.get("_reference"), str)
            and human_attestation_is_bound(
                state,
                workflow_directory,
                metadata,
                metadata["_reference"],
            )
        )
    ]
    human_required = state.get("lane") in {"standard", "full"} and release_state in {
        "staged",
        "deployed",
        "production-observed",
    }
    incident_mutation = (
        state.get("active_mode") == "incident"
        or isinstance(state.get("incident_record"), str)
    ) and release_state in {
        "contained",
        "staged",
        "deployed",
        "production-observed",
    }
    if release_state in {"contained", "staged", "deployed", "production-observed"}:
        required_environment = "staging" if release_state == "staged" else "production"
        allowed_outcomes = {
            "contained": {"contained"},
            "staged": {"observed"},
            "deployed": {"observed"},
            "production-observed": {"observed"},
        }[release_state]
        release_evidence = phase_evidence_metadata.get("release", [])
        matching_e4 = [
            metadata
            for metadata in release_evidence
            if (
                metadata.get("_candidate_matches") == "true"
                and metadata.get("Evidence level") == "E4"
                and metadata.get("Environment") == required_environment
                and metadata.get("Outcome") in allowed_outcomes
                and all(
                    is_concrete_value(metadata.get(field_name))
                    for field_name in E4_REQUIRED_FIELDS
                )
                and parse_observation_window(metadata.get("Observation window")) is not None
                and parse_utc_timestamp(metadata.get("Action at")) is not None
            )
        ]
        if not matching_e4:
            errors.append(
                f"release_state: {release_state!r} requires candidate-matched E4 "
                f"{required_environment} provenance and observation evidence"
            )

        declared_break_glass = any(
            is_concrete_value(metadata.get("Break-glass authorization"))
            for metadata in matching_e4
        )
        break_glass_authorized = has_break_glass_authority(
            state, required_environment
        )
        if declared_break_glass and not break_glass_authorized:
            errors.append(
                "break_glass: E4 declares break glass but no valid authorization "
                "covers the exact candidate and environment"
            )
        using_break_glass = declared_break_glass or (
            not environment_is_authorized(state, required_environment)
            and break_glass_authorized
        )
        if using_break_glass:
            break_glass = state.get("break_glass")
            controlling_e4: list[dict[str, str]] = []
            if isinstance(break_glass, dict):
                authorized_at = parse_utc_timestamp(break_glass.get("authorized_at"))
                expires_at = parse_utc_timestamp(break_glass.get("expires_at"))
                for metadata in matching_e4:
                    observation_window = parse_observation_window(
                        metadata.get("Observation window")
                    )
                    action_at = parse_utc_timestamp(metadata.get("Action at"))
                    if (
                        authorized_at is not None
                        and expires_at is not None
                        and action_at is not None
                        and observation_window is not None
                        and metadata.get("Action") == break_glass.get("action")
                        and metadata.get("Break-glass authorization") == break_glass.get("id")
                        and authorized_at <= action_at <= observation_window[0]
                        and observation_window[1] <= expires_at
                        and incident_mode_covers(
                            state, action_at, observation_window[1]
                        )
                    ):
                        controlling_e4.append(metadata)
                if not controlling_e4:
                    errors.append(
                        "break_glass: one E4 record must bind the exact action and "
                        "authorization id, with Incident mode, Action at, and the complete "
                        "observation window inside the authorization interval"
                    )

                due_at = parse_utc_timestamp(break_glass.get("post_review_due_at"))
                validation_time = current_utc_time()
                post_review_now_required = bool(
                    release_state == "production-observed"
                    or (
                        due_at is not None
                        and validation_time >= due_at
                    )
                )
                if post_review_now_required and controlling_e4:
                    containment_at = min(
                        observation_window[1]
                        for metadata in controlling_e4
                        if (
                            observation_window := parse_observation_window(
                                metadata.get("Observation window")
                            )
                        )
                        is not None
                    )
                    post_review_ok = False
                    for review_metadata in attested_human_reviews:
                        reference = review_metadata.get("_reference")
                        reviewed_at = parse_utc_timestamp(review_metadata.get("Reviewed at"))
                        attested_at = (
                            human_attestation_approval_time(
                                state,
                                workflow_directory,
                                review_metadata,
                                reference,
                            )
                            if isinstance(reference, str)
                            else None
                        )
                        if (
                            due_at is not None
                            and reviewed_at is not None
                            and attested_at is not None
                            and containment_at <= reviewed_at < attested_at <= due_at
                        ):
                            post_review_ok = True
                            break
                    if not post_review_ok:
                        errors.append(
                            "break_glass: accountable-human review after containment and "
                            "its immutable attestation are required by "
                            "post_review_due_at"
                        )
            else:
                errors.append(
                    "break_glass: declared E4 evidence requires a complete break_glass record"
                )
        else:
            if (human_required or incident_mutation) and not attested_human_reviews:
                errors.append(
                    f"release_state: {release_state!r} requires passing "
                    "accountable-human whole-change diff attestation for the exact "
                    "candidate"
                )
            authority_at = envelope_approval_time(state)
            authorized_e4 = [
                metadata
                for metadata in matching_e4
                if (
                    authority_at is not None
                    and (action_at := parse_utc_timestamp(metadata.get("Action at")))
                    is not None
                    and authority_at < action_at
                )
            ]
            if matching_e4 and not authorized_e4:
                errors.append(
                    "approval_envelope: exact environment authority must be approved "
                    "before the E4 action"
                )
            if incident_mutation:
                incident_authorized_e4 = [
                    metadata
                    for metadata in authorized_e4
                    if (
                        (action_at := parse_utc_timestamp(metadata.get("Action at")))
                        is not None
                        and (
                            observation_window := parse_observation_window(
                                metadata.get("Observation window")
                            )
                        )
                        is not None
                        and incident_mode_covers(
                            state, action_at, observation_window[1]
                        )
                    )
                ]
                if authorized_e4 and not incident_authorized_e4:
                    errors.append(
                        "incident action: Incident mode must cover the E4 action and "
                        "complete observation window"
                    )
                authorized_e4 = incident_authorized_e4
            if human_required or incident_mutation:
                pre_action_human_review = False
                for evidence_metadata in authorized_e4:
                    action_at = parse_utc_timestamp(evidence_metadata.get("Action at"))
                    for review_metadata in attested_human_reviews:
                        reference = review_metadata.get("_reference")
                        reviewed_at = parse_utc_timestamp(review_metadata.get("Reviewed at"))
                        attested_at = (
                            human_attestation_approval_time(
                                state,
                                workflow_directory,
                                review_metadata,
                                reference,
                            )
                            if isinstance(reference, str)
                            else None
                        )
                        if (
                            action_at is not None
                            and reviewed_at is not None
                            and attested_at is not None
                            and reviewed_at < attested_at < action_at
                        ):
                            pre_action_human_review = True
                            break
                    if pre_action_human_review:
                        break
                if matching_e4 and not pre_action_human_review:
                    errors.append(
                        "release action: accountable-human review and immutable "
                        "attestation must precede the E4 action"
                    )


def validate_workflow(path: Path, state: dict[str, Any]) -> list[str]:
    """Validate state plus filesystem-backed artifacts and proof references."""

    errors = validate_state(state)
    try:
        validate_workflow_paths(resolve_state_path(path), state, errors)
    except OSError as error:
        errors.append(f"workflow filesystem validation failed: {error}")
    return errors


def next_phase(state: dict[str, Any]) -> str | None:
    """Return the first phase that still needs attention."""

    raw_phases = state.get("phases")
    phases = raw_phases if isinstance(raw_phases, dict) else {}
    if not isinstance(phases, dict):
        return None
    for phase_name in PHASE_NAMES:
        phase = phases.get(phase_name, {})
        if isinstance(phase, dict) and phase.get("status") in NEXT_PHASE_STATUSES:
            return phase_name
    return None


def build_status_payload(
    state: dict[str, Any], state_path: Path | None = None
) -> dict[str, Any]:
    """Build a concise status summary for humans or automation."""

    raw_phases = state.get("phases")
    phases = raw_phases if isinstance(raw_phases, dict) else {}
    phase_statuses = {
        phase_name: phase.get("status")
        for phase_name, phase in phases.items()
        if isinstance(phase, dict)
    }
    raw_slices = state.get("slices")
    slices = raw_slices if isinstance(raw_slices, list) else []
    slice_statuses = [
        {
            "id": slice_state.get("id"),
            "name": slice_state.get("name"),
            "status": slice_state.get("status"),
        }
        for slice_state in slices
        if isinstance(slice_state, dict)
    ]
    errors = (
        validate_workflow(state_path, state)
        if state_path is not None
        else validate_state(state)
    )
    return {
        "feature_name": state.get("feature_name"),
        "slug": state.get("slug"),
        "lane": state.get("lane"),
        "active_mode": state.get("active_mode"),
        "release_state": state.get("release_state"),
        "next_phase": next_phase(state),
        "phases": phase_statuses,
        "slices": slice_statuses,
        "active_blockers": (
            state.get("active_blockers")
            if isinstance(state.get("active_blockers"), list)
            else []
        ),
        "valid": not errors,
        "errors": errors,
    }


def print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=False))


def print_human_status(payload: dict[str, Any]) -> None:
    print(f"Feature: {payload['feature_name']}")
    print(f"Lane: {payload['lane']}")
    print(f"Mode: {payload['active_mode']}")
    print(f"Release state: {payload['release_state']}")
    print(f"Next phase: {payload['next_phase'] or 'none'}")
    print("Phases:")
    for phase_name in PHASE_NAMES:
        print(f"  {phase_name}: {payload['phases'].get(phase_name, 'missing')}")
    print(f"Slices: {len(payload['slices'])}")
    print(f"Blockers: {len(payload['active_blockers'])}")
    print(f"State valid: {'yes' if payload['valid'] else 'no'}")
    for error in payload["errors"]:
        print(f"  error: {error}")


def command_init(args: argparse.Namespace) -> int:
    try:
        state_path = initialize_state(args.plan_directory, args.feature, args.lane)
    except (FileExistsError, ValueError, OSError) as error:
        if args.json:
            print_json({"created": False, "error": str(error)})
        else:
            print(f"error: {error}", file=sys.stderr)
        return 1

    payload = {"created": True, "state_path": str(state_path)}
    if args.json:
        print_json(payload)
    else:
        print(f"Created {state_path}")
    return 0


def command_status(args: argparse.Namespace) -> int:
    state_path = resolve_state_path(args.path)
    try:
        state = read_state(state_path)
    except (ValueError, OSError) as error:
        if args.json:
            print_json({"valid": False, "errors": [str(error)]})
        else:
            print(f"error: {error}", file=sys.stderr)
        return 1

    try:
        payload = build_status_payload(state, state_path)
    except (OSError, TypeError, AttributeError) as error:
        if args.json:
            print_json({"valid": False, "errors": [f"Unable to validate state: {error}"]})
        else:
            print(f"error: Unable to validate state: {error}", file=sys.stderr)
        return 1
    if args.json:
        print_json(payload)
    else:
        print_human_status(payload)
    return 0 if payload["valid"] else 1


def command_validate(args: argparse.Namespace) -> int:
    state_path = resolve_state_path(args.path)
    try:
        state = read_state(state_path)
        errors = validate_workflow(state_path, state)
    except (ValueError, OSError, TypeError, AttributeError) as error:
        errors = [str(error)]

    payload = {"valid": not errors, "errors": errors}
    if args.json:
        print_json(payload)
    elif errors:
        print("State is invalid:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("State is valid.")
    return 0 if not errors else 1


def command_approval_basis(args: argparse.Namespace) -> int:
    """Emit immutable envelope/artifact fields for a new approval record."""

    state_path = resolve_state_path(args.path)
    try:
        state = read_state(state_path)
    except (ValueError, OSError) as error:
        payload = {"valid": False, "errors": [str(error)]}
        if args.json:
            print_json(payload)
        else:
            print(f"error: {error}", file=sys.stderr)
        return 1

    errors: list[str] = []
    validate_approval_envelope(state, errors)
    envelope = state.get("approval_envelope")
    artifacts: list[dict[str, str]] = []
    scope = list(dict.fromkeys(args.scope))
    if not scope:
        errors.append("scope: repeat --scope for every exact authority scope id")
    elif len(scope) != len(args.scope):
        errors.append("scope: duplicate scope ids are not allowed")
    for index, specification in enumerate(args.artifact):
        reference, separator, version = specification.rpartition("=")
        prefix = f"artifact[{index}]"
        if not separator or not reference.strip() or not version.strip():
            errors.append(
                f"{prefix}: expected PATH=VERSION, for example combined-plan.md=v1"
            )
            continue
        artifact_path = resolve_workflow_reference(
            state_path.parent, reference, prefix, errors
        )
        if artifact_path is None:
            continue
        try:
            digest = file_sha256(artifact_path)
        except OSError as error:
            errors.append(f"{prefix}: unable to hash artifact: {error}")
            continue
        artifacts.append(
            {"path": reference, "version": version, "sha256": digest}
        )

    if not isinstance(envelope, dict):
        errors.append("approval_envelope: cannot build approval basis")
        envelope_version = None
        envelope_digest = None
    else:
        envelope_version = envelope.get("version")
        envelope_digest = approval_envelope_sha256(envelope)

    payload = {
        "valid": not errors,
        "errors": errors,
        "approval_basis": {
            "scope": scope,
            "scope_sha256": approval_scope_sha256(scope),
            "envelope_version": envelope_version,
            "envelope_sha256": envelope_digest,
            "artifacts": artifacts,
        },
    }
    if args.json:
        print_json(payload)
    elif errors:
        print("Unable to build approval basis:")
        for error in errors:
            print(f"  - {error}")
    else:
        print_json(payload["approval_basis"])
    return 0 if not errors else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Initialize and validate software-factory workflow state."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a new workflow state.")
    init_parser.add_argument("plan_directory", type=Path)
    init_parser.add_argument("--feature", required=True, help="Human feature name.")
    init_parser.add_argument("--lane", choices=LANES, required=True)
    init_parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    init_parser.set_defaults(handler=command_init)

    status_parser = subparsers.add_parser("status", help="Summarize workflow state.")
    status_parser.add_argument("path", type=Path, help="State file or workflow directory.")
    status_parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    status_parser.set_defaults(handler=command_status)

    validate_parser = subparsers.add_parser("validate", help="Validate workflow state.")
    validate_parser.add_argument("path", type=Path, help="State file or workflow directory.")
    validate_parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    validate_parser.set_defaults(handler=command_validate)

    approval_basis_parser = subparsers.add_parser(
        "approval-basis",
        help="Hash the current envelope and versioned decision artifacts.",
    )
    approval_basis_parser.add_argument(
        "path", type=Path, help="State file or workflow directory."
    )
    approval_basis_parser.add_argument(
        "--scope",
        action="append",
        default=[],
        metavar="SCOPE_ID",
        help="Exact approval scope id; repeat for every authorized scope.",
    )
    approval_basis_parser.add_argument(
        "--artifact",
        action="append",
        default=[],
        metavar="PATH=VERSION",
        help="Versioned workflow artifact to bind; repeat for multiple files.",
    )
    approval_basis_parser.add_argument(
        "--json", action="store_true", help="Emit JSON output."
    )
    approval_basis_parser.set_defaults(handler=command_approval_basis)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
