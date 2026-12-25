"""Attributed London 2024 interview and factor views over canonical records."""

from __future__ import annotations

from copy import deepcopy
from typing import Literal, TypedDict

from tools.evidence_core import canonical_bytes
from tools.investigation_factors import (
    factor_display_label,
    factor_identifiers,
    factor_typed_id,
)
from tools.investigation_representations import (
    MAX_EDGES,
    MAX_NODES,
    MAX_VIEW_BYTES,
    View,
    admit_record,
    entity_index,
    flowchart,
    json_object,
    make_view,
    text,
)
from tools.json_shapes import JsonObject, is_array, is_object, object_rows, require_object

LONDON_PROFILE = "london-protocol-2024-accounts-1"
LONDON_SOURCE_URL = (
    "https://qualitysafety.bmj.com/content/qhc/34/6/413/DC1/embed/"
    "inline-supplementary-material-1.pdf?download=true"
)
# Figure 2, printed page 13. Its examples are not a mandatory leaf taxonomy.
LONDON_CATEGORIES: tuple[tuple[str, str], ...] = (
    ("patient_factors", "Patient Factors"),
    ("individual_staff_factors", "Individual (staff) Factors"),
    ("task", "Task"),
    ("team_factors", "Team Factors"),
    ("work_environmental_factors", "Work Environmental Factors"),
    ("electronic_information_systems_technology", "Electronic Information Systems and Technology"),
    (
        "organisational_management_cultural_factors",
        "Organisational, Management and Cultural Factors",
    ),
    ("institutional_context_factors", "Institutional Context Factors"),
)
BindingKind = Literal[
    "problem",
    "category",
    "interview",
    "account",
    "question",
    "context",
    "factor",
    "unclassified_group",
]


class Account(TypedDict):
    statement_id: str
    participant_role_id: str | None
    attribution_basis_statement_ids: list[str]


class Question(TypedDict):
    id: str
    text: str
    interview_review_id: str
    author_role_id: str
    response_statement_ids: list[str]


class Attribution(TypedDict):
    author_role_id: str
    basis_statement_ids: list[str]
    uncertainty: str | None


class Membership(Attribution):
    factor_id: str
    category_id: str


class Alternative(Attribution):
    from_id: str
    to_id: str


class Specification(TypedDict):
    problem_statement_id: str
    interview_review_ids: list[str]
    accounts: list[Account]
    questions: list[Question]
    context_statement_ids: list[str]
    factor_ids: list[str]
    memberships: list[Membership]
    alternatives: list[Alternative]


class Binding(TypedDict):
    id: str
    kind: BindingKind
    canonical_id: str | None
    taxonomy_id: str | None
    question_id: str | None
    participant_role_id: str | None
    display_label: str


def _rows(value: object, context: str, limit: int) -> list[JsonObject]:
    if not is_array(value) or len(value) > limit:
        raise ValueError(f"{context} must be a bounded array")
    return [require_object(row, context=context) for row in value]


def _ids(
    value: object,
    context: str,
    collection: str,
    indexed: dict[str, tuple[str, JsonObject]],
) -> list[str]:
    identifiers = factor_identifiers(value, context)
    if len(identifiers) > MAX_NODES:
        raise ValueError(f"{context} exceeds the shared reference bound")
    for identifier in identifiers:
        factor_typed_id(identifier, collection, indexed)
    return identifiers


def _stored_ids(value: object, context: str) -> list[str]:
    """Read an already-admitted canonical list without changing repeated references."""
    if not is_array(value):
        raise ValueError(f"{context} must be an array")
    return [text(item, context) for item in value]


def _attribution(row: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Attribution:
    return {
        "author_role_id": factor_typed_id(row["author_role_id"], "roles", indexed),
        "basis_statement_ids": _ids(
            row["basis_statement_ids"], "basis_statement_ids", "statements", indexed
        ),
        "uncertainty": text(row["uncertainty"], "supplied uncertainty")
        if "uncertainty" in row
        else None,
    }


def _specification(value: JsonObject, indexed: dict[str, tuple[str, JsonObject]]) -> Specification:
    required = {
        "schema_version",
        "problem_statement_id",
        "interview_review_ids",
        "accounts",
        "questions",
        "context_statement_ids",
        "factor_ids",
        "memberships",
        "alternatives",
    }
    if set(value) != required:
        raise ValueError("London specification fields are invalid")
    if value["schema_version"] != "london-2024-1":
        raise ValueError("unsupported London specification version")
    problem = factor_typed_id(value["problem_statement_id"], "statements", indexed)
    interviews = _ids(value["interview_review_ids"], "interview_review_ids", "reviews", indexed)
    for identifier in interviews:
        if indexed[identifier][1]["review_type"] != "interview":
            raise ValueError("selected review must have canonical review_type interview")
    accounts: list[Account] = []
    account_ids: set[str] = set()
    for row in _rows(value["accounts"], "accounts", MAX_NODES):
        if set(row) != {"statement_id", "participant_role_id", "attribution_basis_statement_ids"}:
            raise ValueError("London account fields are invalid")
        identity = factor_typed_id(row["statement_id"], "statements", indexed)
        if indexed[identity][1]["kind"] != "reported_account":
            raise ValueError("London source accounts must retain canonical kind reported_account")
        if identity in account_ids or identity == problem:
            raise ValueError("duplicate or overlapping account statement identity")
        account_ids.add(identity)
        participant = row["participant_role_id"]
        accounts.append(
            {
                "statement_id": identity,
                "participant_role_id": None
                if participant is None
                else factor_typed_id(participant, "roles", indexed),
                "attribution_basis_statement_ids": _ids(
                    row["attribution_basis_statement_ids"],
                    "attribution_basis_statement_ids",
                    "statements",
                    indexed,
                ),
            }
        )
    contexts = _ids(value["context_statement_ids"], "context_statement_ids", "statements", indexed)
    if set(contexts) & (account_ids | {problem}):
        raise ValueError("context and account/problem selections overlap")
    if any(indexed[identity][1]["kind"] == "reported_account" for identity in contexts):
        raise ValueError("reported accounts must use the explicit account selection")
    questions: list[Question] = []
    question_ids: set[str] = set()
    for row in _rows(value["questions"], "questions", MAX_NODES):
        if set(row) != {
            "id",
            "text",
            "interview_review_id",
            "author_role_id",
            "response_statement_ids",
        }:
            raise ValueError("London question fields are invalid")
        identity = text(row["id"], "question id")
        if identity in question_ids:
            raise ValueError("duplicate question id")
        question_ids.add(identity)
        review = factor_typed_id(row["interview_review_id"], "reviews", indexed)
        if review not in interviews:
            raise ValueError("question references an unselected interview")
        responses = _ids(
            row["response_statement_ids"], "response_statement_ids", "statements", indexed
        )
        if any(
            response not in account_ids
            or response
            not in _stored_ids(
                indexed[review][1].get("statement_ids", []), "stored interview statements"
            )
            for response in responses
        ):
            raise ValueError("question response is not a selected account in its interview")
        questions.append(
            {
                "id": identity,
                "text": text(row["text"], "supplied question text"),
                "interview_review_id": review,
                "author_role_id": factor_typed_id(row["author_role_id"], "roles", indexed),
                "response_statement_ids": responses,
            }
        )
    factor_ids = _ids(value["factor_ids"], "factor_ids", "factors", indexed)
    selected_factors = set(factor_ids)
    categories = {identity for identity, _ in LONDON_CATEGORIES}
    memberships: list[Membership] = []
    membership_keys: set[tuple[str, str, str]] = set()
    attribution_fields = {"author_role_id", "basis_statement_ids"}
    for row in _rows(value["memberships"], "memberships", MAX_EDGES):
        required = {"factor_id", "category_id"} | attribution_fields
        if not required <= set(row) or not set(row) <= required | {"uncertainty"}:
            raise ValueError("London membership fields are invalid")
        factor = factor_typed_id(row["factor_id"], "factors", indexed)
        if factor not in selected_factors:
            raise ValueError("membership references an unselected factor")
        category = text(row["category_id"], "category id")
        if category not in categories:
            raise ValueError("unknown category in the fixed London 2024 Figure 2 profile")
        attribution = _attribution(row, indexed)
        key = (factor, category, attribution["author_role_id"])
        if key in membership_keys:
            raise ValueError("duplicate factor/category/author membership")
        membership_keys.add(key)
        memberships.append({"factor_id": factor, "category_id": category, **attribution})
    alternatives: list[Alternative] = []
    alternative_keys: set[tuple[frozenset[str], str]] = set()
    allowed_endpoints = account_ids | selected_factors
    for row in _rows(value["alternatives"], "alternatives", MAX_EDGES):
        required = {"from_id", "to_id"} | attribution_fields
        if not required <= set(row) or not set(row) <= required | {"uncertainty"}:
            raise ValueError("London alternative fields are invalid")
        start, end = (
            text(row["from_id"], "alternative from_id"),
            text(row["to_id"], "alternative to_id"),
        )
        if start not in allowed_endpoints or end not in allowed_endpoints or start == end:
            raise ValueError("alternative endpoints must be distinct selected accounts or factors")
        if (start in account_ids) != (end in account_ids):
            raise ValueError("alternative endpoints must be accounts together or factors together")
        attribution = _attribution(row, indexed)
        key = (frozenset((start, end)), attribution["author_role_id"])
        if key in alternative_keys:
            raise ValueError("duplicate alternative pair/author declaration")
        alternative_keys.add(key)
        alternatives.append({"from_id": start, "to_id": end, **attribution})
    return {
        "problem_statement_id": problem,
        "interview_review_ids": interviews,
        "accounts": accounts,
        "questions": questions,
        "context_statement_ids": contexts,
        "factor_ids": factor_ids,
        "memberships": memberships,
        "alternatives": alternatives,
    }


def project_london(
    record: object,
    method_spec: object,
    *,
    expected_fingerprint: str,
    data_class: str = "generated_synthetic",
) -> View:
    """Project declared interview accounts and classification, without approving their use."""
    source = admit_record(record, expected_fingerprint, data_class)
    indexed = entity_index(source)
    supplied_spec = deepcopy(json_object(method_spec, "London specification"))
    spec = _specification(supplied_spec, indexed)
    canonical_relationships = object_rows(source.get("relationships"))
    classified = {row["factor_id"] for row in spec["memberships"]}
    unclassified = [identity for identity in spec["factor_ids"] if identity not in classified]
    used_categories = {row["category_id"] for row in spec["memberships"]}
    visible = {
        spec["problem_statement_id"],
        *spec["interview_review_ids"],
        *(row["statement_id"] for row in spec["accounts"]),
        *spec["context_statement_ids"],
        *spec["factor_ids"],
    }
    canonical_edges = [
        (index, row)
        for index, row in enumerate(canonical_relationships)
        if row["from_id"] in visible and row["to_id"] in visible
    ]
    account_memberships = [
        (review, account["statement_id"])
        for review in spec["interview_review_ids"]
        for account in spec["accounts"]
        if account["statement_id"]
        in _stored_ids(indexed[review][1].get("statement_ids", []), "stored interview statements")
    ]
    associated_accounts = {account for _, account in account_memberships}
    unassociated_accounts = [
        row["statement_id"]
        for row in spec["accounts"]
        if row["statement_id"] not in associated_accounts
    ]
    factor_statements = [
        (identity, text(indexed[identity][1]["statement_id"], "factor statement_id"))
        for identity in spec["factor_ids"]
        if indexed[identity][1]["statement_id"] in visible
    ]
    basis_edge_count = sum(
        identity in visible
        for row in spec["memberships"]
        for identity in row["basis_statement_ids"]
    )
    node_count = 1 + len(LONDON_CATEGORIES) + len(spec["interview_review_ids"])
    node_count += (
        len(spec["accounts"]) + len(spec["questions"]) + len(spec["context_statement_ids"])
    )
    node_count += len(spec["factor_ids"]) + bool(unclassified)
    edge_count = (
        len(LONDON_CATEGORIES) + len(spec["interview_review_ids"]) + len(account_memberships)
    )
    edge_count += len(spec["questions"]) + sum(
        len(row["response_statement_ids"]) for row in spec["questions"]
    )
    edge_count += len(spec["context_statement_ids"]) + len(spec["memberships"]) + basis_edge_count
    edge_count += len(unclassified) + bool(unclassified) + len(spec["alternatives"])
    edge_count += len(canonical_edges) + len(factor_statements)
    if node_count > MAX_NODES or edge_count > MAX_EDGES:
        raise ValueError("London exceeds the shared node or relationship limit")
    bindings: list[Binding] = []
    nodes: dict[str, str] = {}
    node_canonical_ids: dict[str, str | None] = {}
    edges: list[tuple[str, str, str]] = []
    relationships: list[JsonObject] = []

    def stored(prefix: str, identity: str) -> str:
        parts = [factor_display_label(prefix, identity, [], indexed, canonical_relationships)]
        collection, entity = indexed[identity]
        if collection == "factors":
            entity = indexed[text(entity["statement_id"], "factor statement_id")][1]
            collection = "statements"
        if collection == "statements":
            provenance = require_object(entity["provenance"], context="stored provenance")
            parts.append(
                "Complete stored provenance: " + canonical_bytes(provenance).decode("utf-8")
            )
            parts.append(
                factor_display_label(
                    "Canonical record author; not inferred participant",
                    text(provenance["author_role_id"], "record author"),
                    [],
                    indexed,
                    canonical_relationships,
                )
            )
        return text(" | ".join(parts), "London stored label")

    def attributed(prefix: str, row: Attribution) -> str:
        parts = [
            prefix,
            stored("Supplied author role", row["author_role_id"]),
        ]
        if not row["basis_statement_ids"]:
            parts.append("no basis supplied; unsupported declaration")
        for identity in row["basis_statement_ids"]:
            parts.append(stored("Supplied basis", identity))
        parts.append(
            "Supplied uncertainty: " + row["uncertainty"]
            if row["uncertainty"] is not None
            else "uncertainty explanation not supplied"
        )
        return text(" | ".join(parts), "London attribution label")

    def add(
        kind: BindingKind,
        label: str,
        *,
        canonical_id: str | None = None,
        taxonomy_id: str | None = None,
        question_id: str | None = None,
        participant_role_id: str | None = None,
    ) -> str:
        identity = f"n{len(bindings)}"
        node_canonical_ids[identity] = canonical_id
        if canonical_id is not None:
            if canonical_id in nodes:
                raise ValueError("duplicate displayed canonical identity")
            nodes[canonical_id] = identity
        bindings.append(
            {
                "id": identity,
                "kind": kind,
                "canonical_id": canonical_id,
                "taxonomy_id": taxonomy_id,
                "question_id": question_id,
                "participant_role_id": participant_role_id,
                "display_label": text(label, "London display label"),
            }
        )
        return identity

    def link(
        start: str,
        end: str,
        meaning: str,
        kind: str,
        *,
        author_role_id: str | None = None,
        basis_statement_ids: list[str] | None = None,
        category_id: str | None = None,
        question_id: str | None = None,
        canonical_relationship_index: int | None = None,
    ) -> None:
        meaning = text(meaning, "London relationship label")
        edges.append((start, end, meaning))
        relationships.append(
            {
                "from_id": start,
                "to_id": end,
                "meaning": meaning,
                "kind": kind,
                "from_canonical_id": node_canonical_ids[start],
                "to_canonical_id": node_canonical_ids[end],
                "author_role_id": author_role_id,
                "basis_statement_ids": basis_statement_ids
                if basis_statement_ids is not None
                else [],
                "category_id": category_id,
                "question_id": question_id,
                "canonical_relationship_index": canonical_relationship_index,
            }
        )

    problem = spec["problem_statement_id"]
    root = add(
        "problem",
        stored("Supplied investigation focus; original statement kind retained", problem),
        canonical_id=problem,
    )
    taxonomy_nodes: dict[str, str] = {}
    for identity, label in LONDON_CATEGORIES:
        label = f"London 2024 Figure 2 category: {label}; grouping, not a finding"
        if identity not in used_categories:
            label += " | no supplied mapping; not evidence of absence"
        node = add("category", label, taxonomy_id=identity)
        taxonomy_nodes[identity] = node
        link(node, root, "fixed framework scope; no causal inference", "category_scope")
    for identity in spec["interview_review_ids"]:
        review = indexed[identity][1]
        parts = [
            stored(
                "Canonical interview review; status is not endorsement or method approval", identity
            ),
            "Complete stored interview review: " + canonical_bytes(review).decode("utf-8"),
        ]
        for role_id in _stored_ids(review["reviewer_role_ids"], "stored reviewer role IDs"):
            parts.append(stored("Canonical review role; not inferred account participant", role_id))
        node = add("interview", " | ".join(parts), canonical_id=identity)
        link(
            node,
            root,
            "selected interview scope; no approval or chronology inferred",
            "interview_scope",
        )
    for row in spec["accounts"]:
        identity = row["statement_id"]
        parts = [
            stored(
                "Recorded reported account; exact stored wording, not an objective finding",
                identity,
            )
        ]
        if identity in unassociated_accounts:
            parts.append(
                "No selected interview association; retained source account without an inferred interview"
            )
        if row["participant_role_id"] is None:
            parts.append(
                "Participant association unspecified; no identity inferred from record author or reviewers"
            )
        else:
            parts.append(
                stored(
                    "Supplied participant association; identity not verified",
                    row["participant_role_id"],
                )
            )
        if not row["attribution_basis_statement_ids"]:
            parts.append(
                "no participant-attribution basis supplied; association unsupported or unspecified"
            )
        for basis in row["attribution_basis_statement_ids"]:
            parts.append(stored("Supplied participant-attribution basis", basis))
        add(
            "account",
            " | ".join(parts),
            canonical_id=identity,
            participant_role_id=row["participant_role_id"],
        )
    for review, account in account_memberships:
        link(
            nodes[review],
            nodes[account],
            "canonical interview statement reference; completion is not account endorsement",
            "source_account",
        )
    for row in spec["questions"]:
        parts = [
            f"Supplied interview question {row['id']}: {row['text']}",
            stored(
                "Supplied question author; not inferred from interview membership",
                row["author_role_id"],
            ),
            "Question display does not establish that it was asked",
        ]
        if not row["response_statement_ids"]:
            parts.append(
                "No response association supplied in this overlay; actual answer status unknown"
            )
        node = add("question", " | ".join(parts), question_id=row["id"])
        link(
            node,
            nodes[row["interview_review_id"]],
            "supplied question scope; no interview-stage or chronology assertion",
            "question_scope",
            author_role_id=row["author_role_id"],
            question_id=row["id"],
        )
        for response in row["response_statement_ids"]:
            link(
                node,
                nodes[response],
                "supplied response association; not proof the question was asked or the account is true",
                "question_response",
                author_role_id=row["author_role_id"],
                question_id=row["id"],
            )
    for identity in spec["context_statement_ids"]:
        node = add(
            "context",
            stored(
                "Selected context; original strength/problem/support or other statement kind retained",
                identity,
            ),
            canonical_id=identity,
        )
        link(
            node,
            root,
            "selected contextual statement; no support completion or permission inferred",
            "context_scope",
        )
    for identity in spec["factor_ids"]:
        add(
            "factor",
            stored(
                "Canonical factor; category mapping is supplied classification, not method approval",
                identity,
            ),
            canonical_id=identity,
        )
    for factor, statement in factor_statements:
        link(
            nodes[factor],
            nodes[statement],
            "canonical factor statement reference; original kind and review state retained",
            "factor_statement",
        )
    for row in spec["memberships"]:
        meaning = attributed(
            "Supplied candidate-factor category mapping; classification is not causal proof, "
            "canonical acceptance of the method or approval",
            row,
        )
        link(
            nodes[row["factor_id"]],
            taxonomy_nodes[row["category_id"]],
            meaning,
            "candidate_factor_mapping",
            author_role_id=row["author_role_id"],
            basis_statement_ids=row["basis_statement_ids"],
            category_id=row["category_id"],
        )
        for basis in row["basis_statement_ids"]:
            if basis in nodes:
                link(
                    nodes[basis],
                    nodes[row["factor_id"]],
                    f"Supplied classification basis for {row['category_id']}; author {row['author_role_id']}; "
                    "no additional canonical support, cause or finding asserted",
                    "candidate_factor_basis",
                    author_role_id=row["author_role_id"],
                    basis_statement_ids=[basis],
                    category_id=row["category_id"],
                )
    if unclassified:
        group = add(
            "unclassified_group", "Selected factors with no supplied London category mapping"
        )
        link(
            group,
            root,
            "unclassified factor scope; no absence of contribution inferred",
            "unclassified_scope",
        )
        for identity in unclassified:
            link(nodes[identity], group, "no category mapping supplied", "missing_mapping")
    for index, row in canonical_edges:
        start, end = (
            text(row["from_id"], "canonical from_id"),
            text(row["to_id"], "canonical to_id"),
        )
        meaning = (
            f"Canonical declared {row['relation']}: {start} -> {end}; no causal or truth inference"
        )
        if "rationale" in row:
            meaning += " | Complete stored rationale: " + str(row["rationale"])
        link(
            nodes[start],
            nodes[end],
            meaning,
            "canonical_relationship",
            canonical_relationship_index=index,
        )
    for row in spec["alternatives"]:
        meaning = attributed(
            "Supplied alternative comparison; no forced preference, contradiction, chronology or causal order",
            row,
        )
        link(
            nodes[row["from_id"]],
            nodes[row["to_id"]],
            meaning,
            "alternative",
            author_role_id=row["author_role_id"],
            basis_statement_ids=row["basis_statement_ids"],
        )
    reading: JsonObject = {
        "canonical_record": source,
        "method_spec": supplied_spec,
        "source_profile": {
            "id": LONDON_PROFILE,
            "title": "Systems Analysis of Clinical Incidents: The London Protocol 2024",
            "authors": [
                "Charles Vincent",
                "Sally Adams",
                "Tommaso Bellandi",
                "Helen Higham",
                "Philippe Michel",
                "Anthony Staines",
            ],
            "edition": "2024",
            "figure": 2,
            "printed_page": 13,
            "source_url": LONDON_SOURCE_URL,
            "retrieved_on": "2026-12-20",
            "host_article_year": 2025,
            "host_article_doi": "10.1136/bmjqs-2024-017987",
            "source_licence": "CC BY-NC-SA 4.0",
            "rights_scope": (
                "The 2024 author supplement states CC BY-NC-SA 4.0, credit and no commercial re-use. "
                "Only cited category headings and independent representation code are included; "
                "no copied figure, interview instrument or transfer of licence to other material."
            ),
        },
        "bindings": bindings,
        "relationships": relationships,
        "unique_factor_count": len(spec["factor_ids"]),
        "placement_count": len(spec["memberships"]),
        "classified_factor_count": len(classified),
        "unclassified_factor_ids": unclassified,
        "unmapped_category_ids": [
            identity for identity, _ in LONDON_CATEGORIES if identity not in used_categories
        ],
        "interview_count": len(spec["interview_review_ids"]),
        "account_count": len(spec["accounts"]),
        "question_count": len(spec["questions"]),
        "context_statement_count": len(spec["context_statement_ids"]),
        "alternative_count": len(spec["alternatives"]),
        "canonical_relationship_count": len(canonical_edges),
        "questions_without_supplied_response_ids": [
            row["id"] for row in spec["questions"] if not row["response_statement_ids"]
        ],
        "unattributed_account_statement_ids": [
            row["statement_id"] for row in spec["accounts"] if row["participant_role_id"] is None
        ],
        "unassociated_account_statement_ids": unassociated_accounts,
        "unsupported_attribution_account_ids": [
            row["statement_id"]
            for row in spec["accounts"]
            if row["participant_role_id"] is not None and not row["attribution_basis_statement_ids"]
        ],
        "unsupported_membership_count": sum(
            not row["basis_statement_ids"] for row in spec["memberships"]
        ),
        "unsupported_alternative_count": sum(
            not row["basis_statement_ids"] for row in spec["alternatives"]
        ),
        "findings_promoted": False,
        "causal_effect_estimated": False,
        "chronology_inferred": False,
        "preferred_account_inferred": False,
        "participant_identity_verified": False,
        "consent_inferred": False,
        "access_permission_inferred": False,
        "privilege_inferred": False,
        "cultural_approval_inferred": False,
        "support_completion_inferred": False,
        "method_approval_inferred": False,
        "process_approval_inferred": False,
        "audience_release_authorized": False,
    }
    return make_view(
        method="london_protocol",
        profile=LONDON_PROFILE,
        record_fingerprint=expected_fingerprint,
        inputs={"canonical_record": source, "method_spec": supplied_spec},
        mermaid=flowchart(
            "London Protocol 2024 supplied interview accounts and factors",
            [(row["id"], row["display_label"]) for row in bindings],
            edges,
        ),
        reading=reading,
        limitations=[
            "This is a bounded 2024 Figure 2 eight-category account/factor projection, not the historical seven-category guide.",
            "Specific factors are canonical source declarations; the framework's examples are not a mandatory leaf taxonomy.",
            "Exact stored reported-account wording and provenance are retained; no transcript authenticity, source truth or finding is inferred.",
            "Record author and interview reviewers do not establish participant identity; supplied participant associations remain unauthenticated.",
            "Questions, response associations, alternatives and category placements are supplied declarations, not findings or causal links.",
            "Good care, protective factors, recovery and support context keep their canonical kind; support completion is not inferred.",
            "Canonical interview completion or source acceptance does not approve an account, method, mapping or review process.",
            "Alternative orientation and array order do not establish chronology, causal order, preference or consensus.",
            "Human review must separately address access, privilege, cultural participation, wishes, timing and support needs; none is assessed here.",
            "No consent, confidentiality guarantee, permission-filtered audience release or human sign-off is created by this synthetic local view.",
            "Select London for an unanswered account/question/context issue; an existing Yorkshire assessment may already suffice.",
            "Review boundaries require human judgement; no universal stopping rule or mandatory duplicate analysis is imposed.",
            "Native Mermaid flowchart reuse; browser visual and operational qualification are recorded separately.",
        ],
    )


def verify_london_view(view: object) -> bool:
    """Replay the complete declared projection without upgrading its source claims."""
    if not is_object(view):
        return False
    try:
        json_object(view, "London view", limit=MAX_VIEW_BYTES)
        if view.get("method") != "london_protocol":
            return False
        reading = require_object(view.get("reading"), context="reading")
        expected = project_london(
            reading.get("canonical_record"),
            reading.get("method_spec"),
            expected_fingerprint=text(view.get("record_fingerprint"), "record fingerprint"),
        )
        return canonical_bytes(view) == canonical_bytes(expected)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
