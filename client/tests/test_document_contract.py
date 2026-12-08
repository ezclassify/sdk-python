"""Document assessment façade and wire-fidelity contracts."""

from __future__ import annotations

import json

import httpx
import pytest
import respx
from pydantic import ValidationError

from ezclassify_rest_client import (
    EzClassifyClientError,
    InvalidInputError,
    MalformedResponseError,
    connect_context,
)
from ezclassify_rest_client import (
    ContextDocumentAuditResult,
    ContextDocumentDecisionResult,
    ContextAccessDecisionResult,
    GuideActor,
    GuideDeterminationInput,
    GuideEdit,
    GuideEditTarget,
    GuideFindingDetermination,
    GuideWriteRefusal,
    GuideWriteSet,
)
from ezclassify_rest_client import ValidationError as WireValidationError

BASE = "http://localhost:9999"
ROOT = f"{BASE}/v1/ctx/demo/1.0.0"
HEADERS = {"X-EzClassify-Resolved-Version": "1.0.0"}

# The Context description connecting reads; not the answer under test.
_DESCRIPTION = {
    "id": "demo",
    "version": "1.0.0",
    "scheme": {"id": "s", "version": "1.0.0", "resolvedVersion": "1.0.0"},
    "schemes": [{"selector": "s", "id": "s", "version": "1.0.0", "roles": []}],
}


def _resolution() -> dict:
    return {
        "contextId": "demo",
        "requestedVersion": "1.0.0",
        "resolvedVersion": "1.0.0",
        "artifacts": [{"kind": "scheme", "id": "scheme", "version": "1.0.0"}],
    }


def _audit() -> dict:
    return {
        "whole": None,
        "wholes": [],
        "wholeValidation": None,
        "parts": [],
        "wholeCoversParts": None,
        "unmarkedSpans": [
            {
                "scopeId": "unmarked-1",
                "start": 0,
                "end": 3,
                "offsetEncoding": "utf-8-bytes",
            }
        ],
        "proceduralFlags": ["unmarked-text-present"],
        "overallVerdict": "procedural-gap",
        "vocabulary": None,
        "documentDigest": "sha256:document",
        "markingRequirements": {"whole": False, "part": False},
        "guideAssessment": {
            "status": "pending-determination",
            "guides": [
                {
                    "kind": "guide",
                    "id": "g",
                    "version": "1.0.0",
                    "name": "Guide",
                }
            ],
            "nominationCount": 1,
            "unresolvedCount": 1,
            "acceptedCount": 0,
            "rejectedCount": 0,
            "evidenceSpanCount": 1,
            "unitCoverage": [],
            "determinedRequiredWhole": None,
            "projectedRequiredWhole": None,
            "determinedWholeCoverage": None,
            "projectedWholeCoverage": None,
            "writes": None,
        },
        "limitations": [],
    }


def _projection() -> dict:
    return {
        "profile": "summary",
        "detailsComplete": False,
        "omittedFields": ["/result/guideAssessment/evaluation"],
        "counts": {
            "nominations": 1,
            "evidenceSpans": 1,
            "guideUnits": 1,
            "accessRuleResults": 0,
            "contentRequirements": 0,
            "contextRequirements": 0,
        },
    }


def _connect():
    respx.get(ROOT).mock(
        return_value=httpx.Response(200, json=_DESCRIPTION, headers=HEADERS)
    )
    return connect_context(BASE, context_id="demo", context_version="1.0.0")


@respx.mock
def test_audit_returns_typed_envelope_and_preserves_omissions() -> None:
    route = respx.post(f"{ROOT}/document/audit").mock(
        return_value=httpx.Response(
            200,
            json={
                "resolution": _resolution(),
                "result": _audit(),
                "responseProjection": _projection(),
            },
            headers=HEADERS,
        )
    )
    with _connect() as ctx:
        result = ctx.document.audit(
            "é critical 😀",
            guide_determinations={"findings": [], "manualSelections": []},
            response_profile="summary",
        )

    assert isinstance(result, ContextDocumentAuditResult)
    assert result.resolution.resolved_version == "1.0.0"
    assert result.result.document_digest == "sha256:document"
    assert result.result.unmarked_spans[0].text is None
    assert result.result.unmarked_spans[0].offset_encoding == "utf-8-bytes"
    assert result.response_projection is not None
    assert result.response_projection.counts.evidence_spans == 1
    body = json.loads(route.calls.last.request.content)
    assert body["responseProfile"] == "summary"
    assert body["guideDeterminations"]["manualSelections"] == []


def _rule() -> dict:
    return {
        "artifact": {
            "kind": "access",
            "id": "policy",
            "version": "1.0.0",
            "digest": "sha256:policy",
        },
        "ruleId": "allow-team",
        "ruleDigest": "sha256:rule",
        "source": {
            "providerId": "catalog",
            "reproducibility": "reproducible",
            "snapshotId": "sha256:source",
        },
    }


def _evidence() -> dict:
    return {
        "start": 3,
        "end": 9,
        "offsetEncoding": "utf-8-bytes",
        "rule": _rule(),
        "matched": "secret",
    }


def test_full_nested_document_models_are_lossless_and_strict() -> None:
    audit = _audit()
    audit["guideAssessment"]["evaluation"] = {
        "documentDigest": "sha256:document",
        "nominations": [
            {
                "findingId": "finding:1",
                "origin": "lexical",
                "rule": _rule(),
                "ruleName": "High data",
                "reference": "4.2",
                "passage": {"start": 0, "end": 9, "offsetEncoding": "utf-8-bytes"},
                "evidence": [_evidence()],
                "proposedAssertions": [{"categoryId": "level", "conceptId": "HIGH"}],
                "proposedRendered": "HIGH",
                "scopeId": "document",
                "covered": False,
                "rationale": "Keyword match.",
            }
        ],
        "determinations": [],
        "manualSelections": [],
        "unresolvedFindingIds": ["finding:1"],
        "acceptedFindingIds": [],
        "rejectedFindingIds": [],
        "supportCatalog": [
            {
                "supportId": "support:1",
                "assertion": {"categoryId": "level", "conceptId": "HIGH"},
                "rules": [_rule()],
                "evidence": [_evidence()],
                "factReferences": [
                    {"kind": "projected-finding", "factId": "finding:1"}
                ],
            }
        ],
        "units": [
            {
                "scopeId": "document",
                "start": 0,
                "end": 9,
                "offsetEncoding": "utf-8-bytes",
                "determined": None,
                "projected": None,
            }
        ],
        "limitations": [],
    }
    decision_payload = {
        "granted": False,
        "rules": [
            {
                "ruleIndex": 0,
                "name": "Allow team",
                "granted": False,
                "skipped": False,
                "activation": {
                    "matched": True,
                    "assertions": [{"categoryId": "level", "conceptId": "HIGH"}],
                    "contextPaths": ["mission.team"],
                },
                "comparisons": [
                    {
                        "left": {"source": "subject", "path": "team"},
                        "operator": "equals",
                        "right": {"source": "context", "path": "mission.team"},
                        "matched": False,
                        "missing": ["blue"],
                    }
                ],
                "rule": _rule(),
                "reason": "Team mismatch.",
            }
        ],
        "warnings": [],
    }
    result = ContextDocumentAuditResult.from_dict(
        {
            "resolution": _resolution(),
            "result": audit,
        }
    )

    nomination = result.result.guide_assessment.evaluation.nominations[0]
    decision = ContextAccessDecisionResult.from_dict(
        {
            "resolution": _resolution(),
            "result": decision_payload,
        }
    ).result
    assert nomination.evidence[0].rule.rule_digest == "sha256:rule"
    assert nomination.reference == "4.2"
    assert nomination.passage.end == 9
    assert nomination.proposed_rendered == "HIGH"
    assert nomination.scope_id == "document"
    assert nomination.covered is False
    assert result.result.unmarked_spans[0].scope_id == "unmarked-1"
    assert decision.rules[0].comparisons[0].missing == ["blue"]

    malformed = _audit()
    del malformed["documentDigest"]
    with pytest.raises(ValidationError):
        ContextDocumentAuditResult.from_dict(
            {
                "resolution": _resolution(),
                "result": malformed,
            }
        )

    malformed = _audit()
    malformed["unmarkedSpans"] = [
        {"start": 0, "end": 1, "offsetEncoding": "utf-16-code-units"}
    ]
    with pytest.raises(ValidationError):
        ContextDocumentAuditResult.from_dict(
            {
                "resolution": _resolution(),
                "result": malformed,
            }
        )


@respx.mock
def test_typed_guide_determinations_serialize_to_canonical_wire_shape() -> None:
    route = respx.post(f"{ROOT}/document/audit").mock(
        return_value=httpx.Response(
            200,
            json={
                "resolution": _resolution(),
                "result": _audit(),
            },
            headers=HEADERS,
        )
    )
    determinations = GuideDeterminationInput.model_validate(
        {
            "findings": [
                {
                    "findingId": "finding:1",
                    "decision": "rejected",
                    "reason": "False positive.",
                    "proposalOrigin": "analyst-authored",
                }
            ],
            "manualSelections": [],
        }
    )
    with _connect() as ctx:
        ctx.document.audit("record", guide_determinations=determinations)

    body = json.loads(route.calls.last.request.content)
    assert body["guideDeterminations"]["findings"][0]["findingId"] == "finding:1"
    assert body["guideDeterminations"]["manualSelections"] == []


@respx.mock
def test_audit_sends_the_document_date_and_the_actor() -> None:
    route = respx.post(f"{ROOT}/document/audit").mock(
        return_value=httpx.Response(
            200,
            json={"resolution": _resolution(), "result": _audit()},
            headers=HEADERS,
        )
    )
    with _connect() as ctx:
        ctx.document.audit(
            "record",
            document_date="2026-12-05",
            actor=GuideActor(id="jrivera", name="J. Rivera, Program Analyst"),
        )

    body = json.loads(route.calls.last.request.content)
    assert body["documentDate"] == "2026-12-05"
    assert body["actor"] == {"id": "jrivera", "name": "J. Rivera, Program Analyst"}


@respx.mock
def test_audit_omits_the_document_date_and_actor_when_not_given() -> None:
    route = respx.post(f"{ROOT}/document/audit").mock(
        return_value=httpx.Response(
            200,
            json={"resolution": _resolution(), "result": _audit()},
            headers=HEADERS,
        )
    )
    with _connect() as ctx:
        ctx.document.audit("record")

    assert json.loads(route.calls.last.request.content) == {"text": "record"}


def _record() -> dict:
    return {
        "decisionDigest": "sha256:record",
        "decidedAt": "2026-12-05T13:00:00.000Z",
        "actor": {"id": "jrivera", "name": "J. Rivera, Program Analyst"},
        "findingId": "finding:1",
        "decision": "accepted",
        "guide": {
            "kind": "guide",
            "id": "g",
            "version": "1.0.0",
            "name": "Guide",
        },
        "rule": _rule(),
        "ruleName": "High data",
        "reference": "4.2",
        "passageText": "critical public data",
        "passageTruncated": False,
        "evidence": [_evidence()],
        "documentDate": "2026-12-05",
        "documentDigest": "sha256:document",
        "result": {
            "rendered": "HIGH",
            "assertions": [{"categoryId": "level", "conceptId": "HIGH"}],
            "surfaces": [
                {
                    "scopeId": "authority",
                    "label": "Authority",
                    "rendered": "Guide 4.2",
                    "assertions": [
                        {
                            "categoryId": "level",
                            "conceptId": "HIGH",
                            "confidence": "certain",
                            "source": "parse",
                        }
                    ],
                    "valid": True,
                    "errors": [],
                }
            ],
            "basis": [
                {
                    "rule": _rule(),
                    "citation": "Guide 4.2",
                    "statedOn": ["authority"],
                }
            ],
        },
    }


def _decision_answer(recorded: bool = True) -> dict:
    return {
        "resolution": _resolution(),
        "result": {"recorded": recorded, "record": _record(), "report": _audit()},
    }


@respx.mock
def test_decide_posts_one_decision_and_returns_the_record_and_report() -> None:
    route = respx.post(f"{ROOT}/document/decision").mock(
        return_value=httpx.Response(200, json=_decision_answer(), headers=HEADERS)
    )
    with _connect() as ctx:
        answer = ctx.document.decide(
            "critical public data",
            actor=GuideActor(id="jrivera", name="J. Rivera, Program Analyst"),
            determination=GuideFindingDetermination(
                findingId="finding:1", decision="accepted"
            ),
            document_date="2026-12-05",
            response_profile="standard",
        )

    assert isinstance(answer, ContextDocumentDecisionResult)
    assert answer.result.recorded is True
    assert answer.result.record.decision_digest == "sha256:record"
    assert answer.result.record.actor.name == "J. Rivera, Program Analyst"
    assert answer.result.record.result is not None
    assert answer.result.record.result.rendered == "HIGH"
    assert answer.result.record.result.basis[0].citation == "Guide 4.2"
    assert answer.result.report.document_digest == "sha256:document"
    body = json.loads(route.calls.last.request.content)
    assert body == {
        "text": "critical public data",
        "actor": {"id": "jrivera", "name": "J. Rivera, Program Analyst"},
        "determination": {"findingId": "finding:1", "decision": "accepted"},
        "documentDate": "2026-12-05",
        "responseProfile": "standard",
    }
    assert route.calls.last.request.url.query == b""


@respx.mock
def test_decide_accepts_mappings_and_reports_an_unrecorded_decision() -> None:
    respx.post(f"{ROOT}/document/decision").mock(
        return_value=httpx.Response(
            200, json=_decision_answer(recorded=False), headers=HEADERS
        )
    )
    with _connect() as ctx:
        answer = ctx.document.decide(
            "text",
            actor={"id": "a", "name": "A"},
            determination={
                "findingId": "finding:1",
                "decision": "rejected",
                "reason": "No",
            },
        )

    assert answer.result.recorded is False


@respx.mock
@pytest.mark.parametrize(
    "detail", ["invalid-actor", "invalid-document-date", "invalid-reason"]
)
def test_decide_sends_inputs_as_given_and_surfaces_the_runtimes_refusal(
    detail: str,
) -> None:
    route = respx.post(f"{ROOT}/document/decision").mock(
        return_value=httpx.Response(
            400,
            json={
                "code": "INVALID_INPUT",
                "detail": detail,
                "error": "invalid_input",
            },
        )
    )
    with _connect() as ctx:
        with pytest.raises(InvalidInputError) as raised:
            ctx.document.decide(
                "text",
                actor={"id": "  ", "name": "A\nB"},
                document_date="12/05/2026",
                determination={
                    "findingId": "finding:1",
                    "decision": "rejected",
                    "reason": "",
                },
            )

    assert raised.value.detail == detail
    assert json.loads(route.calls.last.request.content) == {
        "text": "text",
        "actor": {"id": "  ", "name": "A\nB"},
        "documentDate": "12/05/2026",
        "determination": {
            "findingId": "finding:1",
            "decision": "rejected",
            "reason": "",
        },
    }


@respx.mock
@pytest.mark.parametrize("missing", ["actor", "determination"])
def test_decide_requires_an_actor_and_a_determination(missing: str) -> None:
    arguments: dict = {
        "actor": {"id": "a", "name": "A"},
        "determination": {"findingId": "finding:1", "decision": "accepted"},
    }
    arguments[missing] = None
    with _connect() as ctx, pytest.raises(TypeError, match=missing):
        ctx.document.decide("text", **arguments)


@respx.mock
def test_decide_is_never_cached() -> None:
    route = respx.post(f"{ROOT}/document/decision").mock(
        return_value=httpx.Response(200, json=_decision_answer(), headers=HEADERS)
    )
    with _connect() as ctx:
        for _ in range(2):
            ctx.document.decide(
                "text",
                actor={"id": "a", "name": "A"},
                determination={"findingId": "finding:1", "decision": "accepted"},
            )

    assert route.call_count == 2


@respx.mock
def test_decide_is_sent_once_when_the_connection_fails() -> None:
    route = respx.post(f"{ROOT}/document/decision").mock(
        side_effect=httpx.ConnectError("reset")
    )
    with _connect() as ctx, pytest.raises(EzClassifyClientError):
        ctx.document.decide(
            "text",
            actor={"id": "a", "name": "A"},
            determination={"findingId": "finding:1", "decision": "accepted"},
        )

    assert route.call_count == 1


@respx.mock
def test_decide_surfaces_the_unknown_finding_refusal_by_detail() -> None:
    respx.post(f"{ROOT}/document/decision").mock(
        return_value=httpx.Response(
            400,
            json={
                "code": "INVALID_INPUT",
                "detail": "unknown-finding",
                "error": "invalid_input",
            },
        )
    )
    with _connect() as ctx, pytest.raises(InvalidInputError) as caught:
        ctx.document.decide(
            "text",
            actor={"id": "a", "name": "A"},
            determination={"findingId": "finding:9", "decision": "accepted"},
        )

    assert caught.value.status_code == 400
    assert caught.value.detail == "unknown-finding"


@respx.mock
def test_decide_refuses_an_answer_without_its_record() -> None:
    answer = _decision_answer()
    del answer["result"]["record"]
    respx.post(f"{ROOT}/document/decision").mock(
        return_value=httpx.Response(200, json=answer, headers=HEADERS)
    )
    with _connect() as ctx, pytest.raises(MalformedResponseError) as caught:
        ctx.document.decide(
            "text",
            actor={"id": "a", "name": "A"},
            determination={"findingId": "finding:1", "decision": "accepted"},
        )

    assert caught.value.path == "$.result.record"


def test_the_actor_refuses_an_unknown_keyword() -> None:
    with pytest.raises(ValidationError):
        GuideActor(id="a", name="A", title="Analyst")


def _write_set_audit(writes: dict | None) -> ContextDocumentAuditResult:
    audit = _audit()
    audit["guideAssessment"]["writes"] = writes
    return ContextDocumentAuditResult.from_dict(
        {"resolution": _resolution(), "result": audit}
    )


def test_writable_set_decodes_typed_edits() -> None:
    result = _write_set_audit(
        {
            "writable": True,
            "edits": [
                {
                    "scopeId": "part-1",
                    "target": {"start": 4, "end": 9},
                    "replaces": "(LOW)",
                    "text": "(HIGH)",
                },
                {
                    "scopeId": "unmarked-1",
                    "target": {"start": 12, "end": 12},
                    "replaces": "",
                    "text": "(HIGH) ",
                },
            ],
            "refused": [],
        }
    )

    writes = result.result.guide_assessment.writes
    assert isinstance(writes, GuideWriteSet)
    assert writes.writable is True
    assert writes.refused == []
    replace, insert = writes.edits
    assert isinstance(replace, GuideEdit)
    assert isinstance(replace.target, GuideEditTarget)
    assert (replace.scope_id, replace.target.start, replace.target.end) == (
        "part-1",
        4,
        9,
    )
    assert (replace.replaces, replace.text) == ("(LOW)", "(HIGH)")
    assert insert.target is not None
    assert insert.target.start == insert.target.end == 12
    assert insert.replaces == ""


def test_refused_set_decodes_typed_refusals_and_no_edits() -> None:
    result = _write_set_audit(
        {
            "writable": False,
            "edits": [],
            "refused": [
                {
                    "scopeId": "part-2",
                    "errors": [
                        {
                            "constraintId": "_exceeds_whole",
                            "message": "The part carries more than its whole.",
                        }
                    ],
                }
            ],
        }
    )

    writes = result.result.guide_assessment.writes
    assert writes is not None
    assert writes.writable is False
    assert writes.edits == []
    refusal = writes.refused[0]
    assert isinstance(refusal, GuideWriteRefusal)
    assert refusal.scope_id == "part-2"
    assert isinstance(refusal.errors[0], WireValidationError)
    assert refusal.errors[0].constraint_id == "_exceeds_whole"


def test_null_writes_means_no_finding_is_accepted() -> None:
    assert _write_set_audit(None).result.guide_assessment.writes is None


def test_edit_with_null_target_is_a_scope_the_host_holds_elsewhere() -> None:
    result = _write_set_audit(
        {
            "writable": True,
            "edits": [
                {
                    "scopeId": "surface:record",
                    "target": None,
                    "replaces": "",
                    "text": "Basis: rule 4.2",
                }
            ],
            "refused": [],
        }
    )

    writes = result.result.guide_assessment.writes
    assert writes is not None
    edit = writes.edits[0]
    assert edit.target is None
    assert edit.replaces == ""
    assert edit.text == "Basis: rule 4.2"


@pytest.mark.parametrize(
    "mutation",
    [
        lambda w: w.pop("writable"),
        lambda w: w["edits"][0].pop("target"),
        lambda w: w["edits"][0].update(target={"start": 1}),
        lambda w: w["edits"][0].update(text=3),
        lambda w: w.update(writable="true"),
    ],
)
def test_write_set_refuses_a_malformed_member(mutation) -> None:
    writes = {
        "writable": True,
        "edits": [
            {
                "scopeId": "part-1",
                "target": {"start": 0, "end": 1},
                "replaces": "x",
                "text": "y",
            }
        ],
        "refused": [],
    }
    mutation(writes)
    with pytest.raises(ValidationError):
        _write_set_audit(writes)
