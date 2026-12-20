"""Tests for the context-bound client surface (connect_context + ctx sub-clients).

Uses respx to mock the HTTP layer; no live server required. The stub stamps the
X-EzClassify-Resolved-Version header so the wrapper can surface it, and every
test asserts the request hit the /v1/ctx/{id}/{version}/* path.
"""

from __future__ import annotations

import json

import httpx
from ezclassify_rest_client import MarkingDocument, MarkingInput, ScanDocumentMarkings
import pytest

import respx

from ezclassify_rest_client import (
    CtxScheme,
    CtxSchemes,
    EzClassifyClientError,
    EzClassifyContext,
    GuideNotFoundError,
    InvalidInputError,
    MalformedResponseError,
    RestClientCredentials,
    connect_context,
)
from ezclassify_rest_client import (
    Assertion,
    CategoryView,
    ConceptView,
    ContextAccessDecisionResult,
    ContextAccessRequirementsResult,
    ContextCrosswalkTranslationResult,
    ContextDescription,
    ContextDocumentAuditResult,
    ContextGuideEvaluationResult,
    ContextGuideScanResult,
    ContextGuideViewResult,
    ContextSchemeAggregateResult,
    ContextSchemeConceptDescriptionResult,
    ContextSchemeCoverageResult,
    ContextSchemeDiffResult,
    ContextSchemeExplainResult,
    ContextSchemeNoticesResult,
    ContextSchemeProcessResult,
    ContextSchemeRenderResult,
    ContextSchemeScanResult,
    ContextSchemeSuggestForCategoriesResult,
    ContextSchemeSuggestResult,
    AccessRules,
    CrosswalkDescription,
    GuideSelection,
    ContextSchemeValidateResult,
    ContextSchemeViewResult,
    LabelPresetView,
    SchemeScope,
)

from .test_request_schema_conformance import OpenApiRequestSchemas

_BASE = "http://localhost:9999"
_CTX = "acme-ctx"
_VER = "1.0.0"
_HDR = {"X-EzClassify-Resolved-Version": "9.9.9"}
_RESOLVED = "X-EzClassify-Resolved-Version"
_COMPOSITION = "X-EzClassify-Resolved-Composition"
_FIRST = "a" * 64
_MOVED = "b" * 64


def _artifact(kind: str, artifact_id: str) -> dict:
    return {"kind": kind, "id": artifact_id, "version": "1.0.0"}


def _rule(kind: str, artifact_id: str, rule_id: str = "r1") -> dict:
    return {
        "artifact": _artifact(kind, artifact_id),
        "ruleId": rule_id,
        "ruleDigest": f"sha256:{rule_id}",
    }


def _access_result(granted: bool = True) -> dict:
    return {
        "name": "Clr",
        "outcome": "granted" if granted else "denied",
        **({} if granted else {"reason": "Insufficient clearance."}),
        "rule": _rule("access", "ap"),
    }


def _envelope(result: object) -> dict:
    return {
        "resolution": {
            "contextId": _CTX,
            "resolvedVersion": "9.9.9",
            "artifacts": [],
            "sources": [],
        },
        "operationLimitations": [],
        "result": result,
    }


_ASSESSMENT = {
    "emitted": [],
    "omitted": [],
    "collapsed": [],
    "conflicts": [],
    "unrepresentable": [],
}


def _validate_result(**overrides: object) -> dict:
    """What validate answers: the facts, both verdicts, one rendering."""
    result = {
        "valid": True,
        "rendered": "H",
        "inputWasValid": True,
        "assertions": [],
        "errors": [],
        "warnings": [],
        "appliedFixes": [],
        "assessment": _ASSESSMENT,
        "recognition": {"status": "complete", "scope": "marking", "unmatched": []},
        "notices": [],
    }
    result.update(overrides)
    return result


def _process_result(**overrides: object) -> dict:
    """What process answers: the validate answer plus the authoring answers."""
    result = _validate_result(
        recognition={
            "status": "complete",
            "scope": "marking",
            "unmatched": [],
            "corrections": [],
        },
        proposedFixes=[],
        renders={},
    )
    result.update(overrides)
    return result


def _aggregate_result(**overrides: object) -> dict:
    result = _validate_result()
    for member in ("inputWasValid", "assessment", "recognition"):
        result.pop(member)
    result.update(overrides)
    return result


def _trace(**overrides: object) -> dict:
    """What explain answers: the step-by-step trace of one process call."""
    trace = {
        "input": "H",
        "schemeId": "levels",
        "entries": [],
        "repairs": [],
        "validationErrors": [],
        "inferences": [],
        "finalAssertions": [],
        "rendered": "H",
    }
    trace.update(overrides)
    return trace


def _full_trace() -> dict:
    """A trace with one of everything it can hold."""
    return _trace(
        entries=[
            {
                "stage": "infer",
                "action": "add",
                "detail": "Added STAFF.",
                "conceptId": "STAFF",
                "conceptName": "STAFF",
                "categoryId": "audience",
                "ruleId": "high-needs-staff",
                "triggerConceptIds": ["H"],
            }
        ],
        repairs=[
            {
                "ruleId": "upper-case",
                "description": "Writes the level in capitals.",
                "before": "h",
                "after": "H",
                "cosmetic": True,
            }
        ],
        validationErrors=[
            {"kind": "rule", "ruleId": "needs-staff", "message": "H needs STAFF."}
        ],
        inferences=[
            {
                "ruleId": "high-needs-staff",
                "conceptId": "STAFF",
                "conceptName": "STAFF",
                "explanation": "H requires STAFF.",
            }
        ],
    )


def _descriptor(component_id: str, version: str = "9.9.9") -> dict:
    """A component reference as the describe body echoes it."""
    return {"id": component_id, "version": "latest", "resolvedVersion": version}


def _describe_body(ctx_id: str = _CTX, version: str = _VER) -> dict:
    """What describing a Context answers: its components, crosswalks included."""
    return {
        "id": ctx_id,
        "version": version,
        "scheme": _descriptor("levels"),
        "schemes": [
            {
                "selector": "levels",
                "id": "levels",
                "version": "9.9.9",
                "roles": ["primary"],
            },
            {
                "selector": "legacy",
                "id": "legacy",
                "version": "2.0.0",
                "roles": ["crosswalk-source"],
            },
        ],
        "guides": [_descriptor("handling")],
        "access": _descriptor("clearance"),
        "crosswalks": [
            _descriptor("levels-to-legacy"),
            _descriptor("legacy-to-levels"),
        ],
    }


def _translation() -> dict:
    """A completed crosswalk translation with every member the contract requires."""
    return {
        "status": "complete",
        "crosswalk": _artifact("crosswalk", "state-to-district"),
        "sourceScheme": _artifact("scheme", "state"),
        "targetScheme": _artifact("scheme", "district"),
        "source": _validate_result(),
        "target": _validate_result(),
        "outcomes": [],
        "selections": [],
    }


def _guide_rule_view(rule_id: str) -> dict:
    """A guide rule as a guide view lists it, with only its required members."""
    return {
        "rule": _rule("guide", "g", rule_id),
        "name": rule_id,
        "outcomeText": "",
        "isComputed": False,
        "matcherLabels": [],
        "dependsOn": [],
        "overrides": [],
    }


def _concept_view(**overrides: object) -> dict:
    """A concept with only the members the contract requires."""
    concept = {
        "id": "L_H",
        "name": "High",
        "views": {"default": "High"},
        "aliases": [],
        "categories": ["level"],
        "parents": [],
        "position": 1,
    }
    concept.update(overrides)
    return concept


def _full_concept_view() -> dict:
    """A concept with every optional member populated."""
    return _concept_view(
        rank=10,
        tier="top",
        members=["L_H1"],
        scopes=["doc"],
        deprecated=False,
        deprecatedMessage="Use L_X.",
        deprecatedReplacement="L_X",
        definition="The high level.",
        citation="Section 3",
        guidance="Use sparingly.",
        rulesReferencing=["H needs STAFF."],
        textInput={"placeholder": "name", "label": "Name", "required": True},
    )


def _category_view(**overrides: object) -> dict:
    """A category with only the members the contract requires."""
    category = {"id": "level", "label": "Level", "required": False}
    category.update(overrides)
    return category


def _full_category_view() -> dict:
    """A category with every optional member populated."""
    return _category_view(
        required=True,
        single=True,
        sort=["position", "alphabetical"],
        positionOverrides={"L_H": 2},
        scopes=["doc"],
        position=1,
        hierarchyRoot=False,
        defaultConcept="L_H",
    )


def _format_view(**overrides: object) -> dict:
    """A format with only the members the contract requires."""
    view = {
        "id": "banner",
        "surface": "whole",
        "mode": "inline",
        "categoryOrder": ["level"],
    }
    view.update(overrides)
    return view


def _label_preset_view() -> dict:
    return {
        "id": "default-label",
        "label": "Default",
        "description": "d",
        "scope": "doc",
    }


class TestFixturesMatchTheContract:
    """The response fixtures above are hand-written, so hold them to the contract.

    Result models decode open, so a fixture that kept a member the contract
    has dropped, or lost one it requires, would still decode, and every test
    built on it would pass against a shape no server sends. Each builder is
    checked against its component with every object closed.
    """

    @pytest.mark.parametrize(
        ("component", "build"),
        [
            ("ValidateResult", _validate_result),
            ("ProcessResult", _process_result),
            ("AggregateResult", _aggregate_result),
            ("ExplanationTrace", _trace),
            ("ExplanationTrace", _full_trace),
            ("MarkingValidation", lambda: _audit_validation("H")),
            ("AccessRuleResult", _access_result),
            ("ContextDescription", _describe_body),
            ("ConceptView", _concept_view),
            ("ConceptView", _full_concept_view),
            ("CategoryView", _category_view),
            ("CategoryView", _full_category_view),
            ("FormatView", _format_view),
            ("LabelPresetView", _label_preset_view),
        ],
    )
    def test_each_result_fixture_is_what_the_contract_declares(
        self, contract, component, build
    ):
        assert contract.validate_closed(component, build()) == []

    def test_the_closed_check_refuses_an_undeclared_member(self, contract):
        undeclared = _process_result(notAMember={"entries": []})
        errors = contract.validate_closed("ProcessResult", undeclared)
        assert errors == ["$: property 'notAMember' is not allowed by the contract"]


@pytest.fixture(scope="module")
def contract() -> OpenApiRequestSchemas:
    """The vendored OpenAPI document, read once for the fixture checks."""
    return OpenApiRequestSchemas.load()


def _describe_route(ctx_id: str = _CTX, version: str = _VER):
    """Register the connect-time describe probe (GET /v1/ctx/{id}/{version})."""
    return respx.get(f"{_BASE}/v1/ctx/{ctx_id}/{version}").mock(
        return_value=httpx.Response(
            200, json=_describe_body(ctx_id, version), headers=_HDR
        )
    )


def _ctx_url(op: str) -> str:
    return f"{_BASE}/v1/ctx/{_CTX}/{_VER}/{op}"


class TestContextProperties:
    @respx.mock
    def test_context_id_property(self):
        ctx = _connect()
        assert ctx.context_id == _CTX
        ctx.close()

    @respx.mock
    def test_context_manager_closes_transport_on_exit(self):
        _describe_route()
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            assert not ctx._client.is_closed
        assert ctx._client.is_closed


class TestConnect:
    @respx.mock
    def test_an_omitted_version_lets_the_server_choose(self):
        # No token: the server answers with its newest published version.
        describe = respx.get(f"{_BASE}/v1/ctx/{_CTX}/latest").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_RESOLVED: "2.4.0"}
            )
        )
        process = respx.post(f"{_BASE}/v1/ctx/{_CTX}/scheme/process").mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_RESOLVED: "2.4.0"}
            )
        )
        with connect_context(_BASE, context_id=_CTX) as ctx:
            assert ctx.version is None
            assert ctx.resolved_version == "2.4.0"
            ctx.scheme.process("H")
        # The bare Context URL lists versions, so describing asks for latest,
        # which the server resolves exactly as it resolves an omitted version.
        assert [call.request.url.path for call in describe.calls] == [
            f"/v1/ctx/{_CTX}/latest",
        ]
        assert "x-ezclassify-context-token" not in process.calls.last.request.headers

    @pytest.mark.parametrize("version", [None, ""])
    def test_an_empty_or_missing_version_is_omitted(self, version):
        ctx = EzClassifyContext(_BASE, context_id=_CTX, context_version=version)
        assert ctx.version is None
        assert ctx._op_path("scheme/process") == f"/v1/ctx/{_CTX}/scheme/process"
        ctx.close()

    @respx.mock
    def test_latest_by_name_is_carried_in_every_path(self):
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/latest").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_RESOLVED: "2.4.0"}
            )
        )
        process = respx.post(f"{_BASE}/v1/ctx/{_CTX}/latest/scheme/process").mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_RESOLVED: "2.4.0"}
            )
        )
        with connect_context(_BASE, context_id=_CTX, context_version="latest") as ctx:
            assert ctx.version == "latest"
            ctx.scheme.process("H")
        assert process.called

    @respx.mock
    def test_resolves_via_describe_endpoint(self):
        route = _describe_route()
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        assert route.called
        assert route.calls.last.request.method == "GET"
        assert route.calls.last.request.url.path == f"/v1/ctx/{_CTX}/{_VER}"
        assert ctx.resolved_version == "9.9.9"
        ctx.close()

    @respx.mock
    def test_connects_to_a_context_whose_describe_lists_crosswalks(self):
        route = _describe_route()
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            assert ctx.resolved_version == "9.9.9"
        described = json.loads(route.calls.last.response.content)
        assert [c["id"] for c in described["crosswalks"]] == [
            "levels-to-legacy",
            "legacy-to-levels",
        ]

    @respx.mock
    def test_encodes_special_chars_in_path(self):
        route = respx.get(url__regex=r".*/v1/ctx/.*").mock(
            return_value=httpx.Response(200, json=_describe_body(), headers=_HDR)
        )
        connect_context(
            _BASE, context_id="tenant a/marking", context_version="0.1.0+gov"
        )
        url = str(route.calls.last.request.url)
        assert "/v1/ctx/tenant%20a%2Fmarking/0.1.0%2Bgov" in url


def _connect():
    _describe_route()
    return connect_context(_BASE, context_id=_CTX, context_version=_VER)


class TestDescribe:
    """``describe`` answers what the Context is made of, typed, from held state."""

    @respx.mock
    def test_reads_every_component_with_declared_and_resolved_versions(self):
        route = _describe_route()
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            description = ctx.describe()
        assert route.call_count == 1  # connect read it; describe holds it
        assert isinstance(description, ContextDescription)
        assert (description.id, description.version) == (_CTX, _VER)
        assert description.scheme.id == "levels"
        assert description.scheme.version == "latest"
        assert description.scheme.resolved_version == "9.9.9"
        assert [g.id for g in description.guides] == ["handling"]
        assert description.access is not None and description.access.id == "clearance"
        assert [c.id for c in description.crosswalks] == [
            "levels-to-legacy",
            "legacy-to-levels",
        ]
        assert all(c.resolved_version == "9.9.9" for c in description.crosswalks)
        assert [(x.selector, x.roles) for x in description.schemes] == [
            ("levels", ["primary"]),
            ("legacy", ["crosswalk-source"]),
        ]

    @respx.mock
    def test_layers_are_the_composed_schemes_layers_in_order(self):
        body = _describe_body()
        body["scheme"]["layers"] = [_descriptor("base"), _descriptor("overlay")]
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(200, json=body, headers=_HDR)
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            layers = ctx.describe().layers
        assert [layer.id for layer in layers] == ["base", "overlay"]
        assert layers[1].resolved_version == "9.9.9"

    @respx.mock
    def test_a_context_that_declares_nothing_optional_answers_empty_collections(self):
        body = _describe_body()
        for member in ("guides", "access", "crosswalks"):
            del body[member]
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(200, json=body, headers=_HDR)
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            description = ctx.describe()
        assert description.guides == [] and description.crosswalks == []
        assert description.layers == [] and description.access is None

    @respx.mock
    def test_connect_reads_it_once_and_clear_cache_keeps_it(self):
        route = _describe_route()
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            ctx.describe()
            ctx.describe()
            ctx.clear_cache()
            ctx.describe()
        assert route.call_count == 1

    @respx.mock
    def test_each_caller_gets_its_own_description(self):
        _describe_route()
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            first = ctx.describe()
            first.guides.clear()
            assert [g.id for g in ctx.describe().guides] == ["handling"]

    @respx.mock
    def test_a_body_that_is_not_a_description_is_refused_and_not_held(self):
        route = respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            side_effect=[
                httpx.Response(200, json={"id": _CTX}, headers=_HDR),
                httpx.Response(200, json=_describe_body(), headers=_HDR),
            ]
        )
        ctx = EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER)
        with ctx:
            with pytest.raises(MalformedResponseError) as raised:
                ctx.describe()
            assert ctx.describe().id == _CTX
        assert raised.value.path == "$.version"
        assert route.call_count == 2

    @respx.mock
    def test_connect_refuses_a_description_the_contract_does_not_allow(self):
        body = _describe_body()
        body["scheme"].pop("resolvedVersion")
        route = respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(200, json=body, headers=_HDR)
        )
        with pytest.raises(MalformedResponseError) as raised:
            connect_context(_BASE, context_id=_CTX, context_version=_VER)
        assert raised.value.path == "$.scheme.resolvedVersion"
        assert route.call_count == 1

    @respx.mock
    def test_an_unknown_context_raises_the_client_error(self):
        route = respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(404, json={"error": "No such context"})
        )
        with pytest.raises(EzClassifyClientError) as caught:
            connect_context(_BASE, context_id=_CTX, context_version=_VER)
        assert caught.value.status_code == 404
        assert route.call_count == 1


class TestHeldResources:
    """The six scheme resource reads are connection state, read once and held."""

    @respx.mock
    def test_a_resource_is_read_once_and_kept_through_clear_cache(self):
        route = respx.get(_ctx_url("scheme/concepts")).mock(
            return_value=httpx.Response(200, json=[_concept_view()], headers=_HDR)
        )
        with _connect() as ctx:
            ctx.scheme.concepts()
            ctx.scheme.concepts()
            ctx.clear_cache()
            ctx.scheme.concepts()
        assert route.call_count == 1

    @respx.mock
    def test_each_scheme_holds_its_own_resources(self):
        route = respx.get(_ctx_url("scheme/scopes")).mock(
            return_value=httpx.Response(200, json=[], headers=_HDR)
        )
        with _connect() as ctx:
            ctx.scheme.scopes()
            ctx.schemes.get("legacy").scopes()
            ctx.schemes.get("legacy").scopes()
        assert [call.request.url.query for call in route.calls] == [
            b"",
            b"scheme=legacy",
        ]

    @respx.mock
    def test_an_unpinned_binding_reads_resources_at_the_described_version(self):
        describe = respx.get(f"{_BASE}/v1/ctx/{_CTX}/latest").mock(
            return_value=httpx.Response(
                200, json=_describe_body(version="4.2.0"), headers={_RESOLVED: "4.2.0"}
            )
        )
        concepts = respx.get(f"{_BASE}/v1/ctx/{_CTX}/4.2.0/scheme/concepts").mock(
            return_value=httpx.Response(200, json=[_concept_view()])
        )
        for version in (None, "latest"):
            with connect_context(
                _BASE, context_id=_CTX, context_version=version
            ) as ctx:
                ctx.scheme.concepts()
        assert concepts.call_count == 2
        assert describe.call_count == 2

    @respx.mock
    def test_each_caller_gets_its_own_resource_list(self):
        respx.get(_ctx_url("scheme/concepts")).mock(
            return_value=httpx.Response(200, json=[_concept_view()], headers=_HDR)
        )
        with _connect() as ctx:
            first = ctx.scheme.concepts()
            first.clear()
            assert len(ctx.scheme.concepts()) == 1

    @respx.mock
    def test_a_malformed_resource_is_not_held(self):
        route = respx.get(_ctx_url("scheme/concepts")).mock(
            side_effect=[
                httpx.Response(200, json=[{"id": "L_H"}], headers=_HDR),
                httpx.Response(200, json=[_concept_view()], headers=_HDR),
            ]
        )
        with _connect() as ctx:
            with pytest.raises(MalformedResponseError):
                ctx.scheme.concepts()
            assert len(ctx.scheme.concepts()) == 1
        assert route.call_count == 2


class TestTokenDefaultedBinding:
    """With a context token, an omitted version is the token's default."""

    _TOKEN = RestClientCredentials(context_token="signed-context-token")

    @respx.mock
    def test_operations_carry_no_version_segment(self):
        describe = respx.get(f"{_BASE}/v1/ctx/{_CTX}/latest").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_RESOLVED: "3.1.0"}
            )
        )
        process = respx.post(f"{_BASE}/v1/ctx/{_CTX}/scheme/process").mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_RESOLVED: "3.1.0"}
            )
        )
        with connect_context(_BASE, context_id=_CTX, credentials=self._TOKEN) as ctx:
            assert ctx.version is None and ctx.resolved_version == "3.1.0"
            ctx.scheme.process("H")
        # The bare Context URL lists versions, so the description asks for latest.
        assert describe.call_count == 1
        assert process.calls.last.request.headers["x-ezclassify-context-token"] == (
            "signed-context-token"
        )

    @respx.mock
    def test_entries_expire_like_latest(self, monkeypatch):
        from ezclassify_rest_client import _response_cache

        clock = [10.0]
        monkeypatch.setattr(_response_cache, "monotonic", lambda: clock[0])
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/latest").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_RESOLVED: "3.1.0"}
            )
        )
        process = respx.post(f"{_BASE}/v1/ctx/{_CTX}/scheme/process").mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_RESOLVED: "3.1.0"}
            )
        )
        with connect_context(
            _BASE, context_id=_CTX, context_version=None, credentials=self._TOKEN
        ) as ctx:
            ctx.scheme.process("H")
            ctx.scheme.process("H")
            assert process.call_count == 1
            clock[0] += 3601.0
            ctx.scheme.process("H")
        assert process.call_count == 2


class TestResponseCache:
    @respx.mock
    def test_repeated_process_reads_make_one_wire_request(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        with _connect() as ctx:
            assert ctx.scheme.process("H").result.rendered == "H"
            assert ctx.scheme.process("H").result.rendered == "H"
            assert route.call_count == 1
            ctx.scheme.process("OTHER")
            assert route.call_count == 2

    @respx.mock
    def test_key_uses_canonical_body_and_keeps_distinct_inputs(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        with _connect() as ctx:
            ctx.scheme.process(
                "H",
                document=MarkingDocument(
                    whole=MarkingInput(marking="H", assertions=[])
                ),
            )
            ctx.scheme.process(
                "H",
                document=MarkingDocument(
                    whole=MarkingInput(assertions=[], marking="H")
                ),
            )
            assert route.call_count == 1
            ctx.scheme.process(
                "H", document=MarkingDocument(whole=MarkingInput(marking="H"))
            )
            assert route.call_count == 2

    def test_the_cached_operations_are_the_set_every_sdk_caches(self):
        # Every EzClassify client caches the same operations, no wider and no
        # narrower, so an integrator moving between SDKs gets the same number
        # of round trips.
        from ezclassify_rest_client import context

        assert set(context._CACHED_POSTS) == {
            "scheme/process",
            "scheme/validate",
            "scheme/explain",
            "scheme/render",
            "scheme/diff",
            "scheme/aggregate",
            "scheme/apply-preset",
            "scheme/suggest",
            "scheme/suggest-for-categories",
            "scheme/scan",
        }
        assert set(context._CACHED_GETS) == {
            "scheme/describe-concept",
            "access/rules",
            "crosswalk/describe",
            "scheme/view",
            "guide/view",
        }

    @respx.mock
    def test_every_request_field_that_changes_the_answer_is_in_the_key(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        with _connect() as ctx:
            ctx.scheme.process("H")
            ctx.scheme.process("H", outputs=["marking/short"])
            ctx.scheme.process("H", outputs=["marking/long"])
            ctx.scheme.process("H", outputs=["marking/long", "marking/short"])
            ctx.scheme.process("H", suggest_for=["level"])
            ctx.scheme.process("H", input_format="short")
            ctx.scheme.process("H", output_format="marking/long")
            ctx.scheme.process("H", scope="portion")
            ctx.scheme.process("H", document=MarkingDocument(parts=["L"]))
            ctx.scheme.process("H", role="part")
            ctx.scheme.process(
                "H", assertions=[Assertion(categoryId="level", conceptId="H")]
            )
            assert route.call_count == 11
            # The same request again, in any keyword order, is already held.
            ctx.scheme.process("H", suggest_for=["level"])
            ctx.scheme.process("H", outputs=["marking/long", "marking/short"])
            assert route.call_count == 11

    @respx.mock
    def test_validate_given_text_and_given_facts_are_different_requests(self):
        route = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        facts = [Assertion(categoryId="level", conceptId="H")]
        with _connect() as ctx:
            ctx.scheme.validate("H")
            ctx.scheme.validate(assertions=facts)
            ctx.scheme.validate("H", role="part")
            ctx.scheme.validate("H", document=MarkingDocument(parts=["L"]))
            assert route.call_count == 4
            ctx.scheme.validate("H")
            ctx.scheme.validate(assertions=facts)
            assert route.call_count == 4

    @respx.mock
    def test_explain_is_cached_apart_from_process_for_the_same_body(self):
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        explain = respx.post(_ctx_url("scheme/explain")).mock(
            return_value=httpx.Response(200, json=_envelope(_trace()), headers=_HDR)
        )
        with _connect() as ctx:
            assert isinstance(ctx.scheme.process("H"), ContextSchemeProcessResult)
            assert isinstance(ctx.scheme.explain("H"), ContextSchemeExplainResult)
            ctx.scheme.process("H")
            ctx.scheme.explain("H")
            assert json.loads(process.calls.last.request.content) == json.loads(
                explain.calls.last.request.content
            )
            assert process.call_count == 1
            assert explain.call_count == 1

    @respx.mock
    def test_suggest_for_categories_is_cached_by_its_categories(self):
        route = respx.post(_ctx_url("scheme/suggest-for-categories")).mock(
            side_effect=lambda request: httpx.Response(
                200,
                json=_envelope(
                    {
                        category: {"suggestions": [], "warnings": []}
                        for category in json.loads(request.content)["categoryIds"]
                    }
                ),
                headers=_HDR,
            )
        )
        with _connect() as ctx:
            ctx.scheme.suggest_for_categories([], ["level"])
            ctx.scheme.suggest_for_categories([], ["level"])
            assert route.call_count == 1
            ctx.scheme.suggest_for_categories([], ["level", "audience"])
            assert route.call_count == 2

    @respx.mock
    def test_access_decisions_still_make_one_request_per_decision(self):
        route = respx.post(_ctx_url("access/check")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope({"granted": True, "rules": [], "warnings": []}),
                headers=_HDR,
            )
        )
        with _connect() as ctx:
            assert ctx.access.check([], {}).result.granted
            assert ctx.access.check([], {}).result.granted
            assert route.call_count == 2

    @respx.mock
    def test_a_caller_mutating_its_result_cannot_change_what_others_hold(self):
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        with _connect() as ctx:
            first = ctx.scheme.process("H")
            assert first.result.recognition is not None
            first.result.recognition.corrections.append({"edited": True})
            first.result.recognition.unmatched.append("edited")
            second = ctx.scheme.process("H")
            assert second.result.recognition is not None
            assert second.result.recognition.corrections == []
            assert second.result.recognition.unmatched == []

    @respx.mock
    def test_malformed_success_is_not_retained(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            side_effect=[
                httpx.Response(200, json={"result": {}}, headers=_HDR),
                httpx.Response(200, json=_envelope(_process_result()), headers=_HDR),
            ]
        )
        with _connect() as ctx:
            with pytest.raises(MalformedResponseError) as raised:
                ctx.scheme.process("H")
            assert raised.value.path == "$.resolution"
            assert ctx.scheme.process("H").result.rendered == "H"
            assert route.call_count == 2

    @pytest.mark.parametrize(
        ("op", "ttl"),
        [
            ("scheme/scan", 120.0),
            ("scheme/process", 300.0),
            ("scheme/view", 300.0),
            ("scheme/describe-concept", 3600.0),
            ("access/rules", 3600.0),
            ("crosswalk/describe", 3600.0),
        ],
    )
    def test_unpinned_answers_live_the_fixed_ttl_and_pinned_ones_forever(self, op, ttl):
        unpinned = EzClassifyContext(_BASE, context_id=_CTX, context_version="latest")
        pinned = EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER)
        assert unpinned._cache_ttl(op) == ttl
        assert pinned._cache_ttl(op) == float("inf")
        unpinned.close()
        pinned.close()

    @respx.mock
    def test_a_moved_resolved_version_alone_clears_nothing(self):
        # Only the composition says whether held answers still hold; a new
        # resolved version always arrives with a new composition.
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/latest").mock(
            return_value=httpx.Response(
                200,
                json=_describe_body(),
                headers={_RESOLVED: "1.0.0", _COMPOSITION: _FIRST},
            )
        )
        process = respx.post(f"{_BASE}/v1/ctx/{_CTX}/latest/scheme/process").mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_RESOLVED: "1.0.0"}
            )
        )
        respx.post(f"{_BASE}/v1/ctx/{_CTX}/latest/scheme/suggest").mock(
            return_value=httpx.Response(
                200,
                json=_envelope({"suggestions": [], "warnings": []}),
                headers={_RESOLVED: "2.0.0", _COMPOSITION: _FIRST},
            )
        )
        with connect_context(_BASE, context_id=_CTX, context_version="latest") as ctx:
            ctx.scheme.process("H")
            ctx.scheme.suggest("H")
            assert ctx.resolved_version == "2.0.0"
            ctx.scheme.process("H")
        assert process.call_count == 1

    @pytest.mark.parametrize("status", [200, 400])
    @respx.mock
    def test_an_answer_naming_another_composition_drops_everything_held(self, status):
        describe = respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_COMPOSITION: _FIRST}
            )
        )
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_COMPOSITION: _FIRST}
            )
        )
        summary = respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(
                200, json=_SUMMARY_BODY, headers={_COMPOSITION: _FIRST}
            )
        )
        suggest_body = (
            _envelope({"suggestions": [], "warnings": []})
            if status == 200
            else {"error": "bad", "code": "INVALID_INPUT", "detail": "filter: x"}
        )
        respx.post(_ctx_url("scheme/suggest")).mock(
            return_value=httpx.Response(
                status, json=suggest_body, headers={_COMPOSITION: _MOVED}
            )
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            ctx.scheme.process("H")
            ctx.scheme.summary()
            if status == 200:
                ctx.scheme.suggest("H")
            else:
                with pytest.raises(InvalidInputError):
                    ctx.scheme.suggest("H")
            ctx.scheme.process("H")
            ctx.scheme.summary()
            ctx.describe()
        assert (process.call_count, summary.call_count, describe.call_count) == (
            2,
            2,
            2,
        )

    @respx.mock
    def test_a_resource_read_that_reports_a_move_is_held_under_the_new_one(self):
        describe = respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_COMPOSITION: _FIRST}
            )
        )
        summary = respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(
                200, json=_SUMMARY_BODY, headers={_COMPOSITION: _MOVED}
            )
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            ctx.scheme.summary()
            ctx.scheme.summary()
        assert (summary.call_count, describe.call_count) == (1, 1)

    @respx.mock
    def test_a_move_back_to_an_earlier_composition_is_a_move(self):
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_COMPOSITION: _FIRST}
            )
        )
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(200, json=_envelope(_process_result()))
        )
        refusal = {"error": "bad", "code": "INVALID_INPUT", "detail": "filter: x"}
        suggest = respx.post(_ctx_url("scheme/suggest")).mock(
            side_effect=[
                httpx.Response(400, json=refusal, headers={_COMPOSITION: c})
                for c in (_MOVED, _FIRST)
            ]
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            ctx.scheme.process("H")
            for _ in range(2):
                with pytest.raises(InvalidInputError):
                    ctx.scheme.suggest("H")
                ctx.scheme.process("H")
        assert (process.call_count, suggest.call_count) == (3, 2)

    @respx.mock
    def test_a_response_without_a_composition_changes_nothing(self):
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(
                200, json=_describe_body(), headers={_COMPOSITION: _FIRST}
            )
        )
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_COMPOSITION: _FIRST}
            )
        )
        respx.post(_ctx_url("scheme/suggest")).mock(
            return_value=httpx.Response(429, json={"error": "slow", "retryAfter": 1})
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            ctx.scheme.process("H")
            with pytest.raises(EzClassifyClientError):
                ctx.scheme.suggest("H")
            ctx.scheme.process("H")
        assert process.call_count == 1

    @respx.mock
    def test_disable_cache_keeps_scheme_reads_on_the_wire(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        _describe_route()
        with connect_context(
            _BASE, context_id=_CTX, context_version=_VER, disable_cache=True
        ) as ctx:
            ctx.scheme.process("H")
            ctx.scheme.process("H")
            assert route.call_count == 2

    @respx.mock
    def test_unauthorized_response_discards_cached_answers(self):
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        respx.post(_ctx_url("access/check")).mock(
            return_value=httpx.Response(401, json={"error": "unauthorized"})
        )
        with _connect() as ctx:
            ctx.scheme.process("H")
            with pytest.raises(EzClassifyClientError):
                ctx.access.check([], {})
            ctx.scheme.process("H")
            assert process.call_count == 2

    @pytest.mark.parametrize("method", ["POST", "GET"])
    @respx.mock
    def test_the_runtime_denial_discards_cached_answers(self, method):
        # A deployment running authentication answers an unauthenticated
        # request with a 404 and exactly this body, so it refuses the caller
        # the same way a 401 does.
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        denial = httpx.Response(
            404, json={"code": "NOT_FOUND", "message": "Not found."}
        )
        if method == "POST":
            respx.post(_ctx_url("access/check")).mock(return_value=denial)
        else:
            respx.get(_ctx_url("access/rules")).mock(return_value=denial)
        with _connect() as ctx:
            ctx.scheme.process("H")
            with pytest.raises(EzClassifyClientError) as failure:
                if method == "POST":
                    ctx.access.check([], {})
                else:
                    ctx.access.rules()
            assert failure.value.status_code == 404
            ctx.scheme.process("H")
            assert process.call_count == 2

    @pytest.mark.parametrize(
        "body",
        [
            {
                "code": "NOT_FOUND",
                "message": "Not found.",
                "detail": {"resource": {"kind": "preset", "id": "banner"}},
            },
            {"code": "NOT_FOUND", "message": "Preset not found."},
            {"code": "NOT_FOUND", "message": "Missing context."},
        ],
    )
    @respx.mock
    def test_a_resource_not_found_keeps_cached_answers(self, body):
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        respx.post(_ctx_url("scheme/apply-preset")).mock(
            return_value=httpx.Response(404, json=body)
        )
        with _connect() as ctx:
            ctx.scheme.process("H")
            with pytest.raises(EzClassifyClientError):
                ctx.scheme.apply_preset("banner")
            ctx.scheme.process("H")
            assert process.call_count == 1

    @respx.mock
    def test_guide_and_document_calls_are_not_cached(self):
        guide = respx.post(_ctx_url("guide/scan")).mock(
            return_value=httpx.Response(200, json=_envelope([]), headers=_HDR)
        )
        with _connect() as ctx:
            ctx.guide.scan("text")
            ctx.guide.scan("text")
            assert guide.call_count == 2
            assert not ctx._caches("POST", "document/audit")


class TestScheme:
    def test_named_envelope_from_dict_keeps_concrete_result_type(self):
        result = ContextSchemeProcessResult.from_dict(_envelope(_process_result()))
        assert isinstance(result, ContextSchemeProcessResult)
        assert result.result.rendered == "H"

    @respx.mock
    def test_suggest_for_categories_answers_the_map_by_category(self):
        route = respx.post(_ctx_url("scheme/suggest-for-categories")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "level": {"suggestions": [], "warnings": []},
                        "audience": {
                            "suggestions": [
                                {
                                    "conceptId": "staff",
                                    "categoryId": "audience",
                                    "label": "STAFF",
                                    "description": "Staff only",
                                    "name": "Staff",
                                    "views": {"default": "STAFF"},
                                    "kind": "concept",
                                    "group": "",
                                    "selected": False,
                                    "order": 0,
                                }
                            ],
                            "warnings": [],
                        },
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.suggest_for_categories(
            [Assertion(categoryId="level", conceptId="high")], ["level", "audience"]
        )
        assert isinstance(result, ContextSchemeSuggestForCategoriesResult)
        assert set(result.result) == {"level", "audience"}
        assert result.result["audience"].suggestions[0].label == "STAFF"
        assert json.loads(route.calls.last.request.content) == {
            "assertions": [
                {
                    "categoryId": "level",
                    "conceptId": "high",
                    "source": "parse",
                    "confidence": "certain",
                }
            ],
            "categoryIds": ["level", "audience"],
        }

    @respx.mock
    def test_suggest_for_categories_naming_none_accepts_an_empty_map(self):
        respx.post(_ctx_url("scheme/suggest-for-categories")).mock(
            return_value=httpx.Response(200, json=_envelope({}), headers=_HDR)
        )
        assert _connect().scheme.suggest_for_categories([], []).result == {}

    @pytest.mark.parametrize("disable_cache", [False, True])
    @respx.mock
    def test_suggest_for_categories_refuses_an_answer_missing_a_category(
        self, disable_cache
    ):
        route = respx.post(_ctx_url("scheme/suggest-for-categories")).mock(
            side_effect=[
                httpx.Response(
                    200,
                    json=_envelope({"level": {"suggestions": [], "warnings": []}}),
                    headers=_HDR,
                ),
                httpx.Response(
                    200,
                    json=_envelope(
                        {
                            "level": {"suggestions": [], "warnings": []},
                            "audience": {"suggestions": [], "warnings": []},
                        }
                    ),
                    headers=_HDR,
                ),
            ]
        )
        _describe_route()
        with connect_context(
            _BASE, context_id=_CTX, context_version=_VER, disable_cache=disable_cache
        ) as ctx:
            with pytest.raises(MalformedResponseError, match="no result for: audience"):
                ctx.scheme.suggest_for_categories([], ["level", "audience"])
            # The malformed answer was not kept, so asking again reaches the
            # server instead of failing from memory.
            retried = ctx.scheme.suggest_for_categories([], ["level", "audience"])
            assert set(retried.result) == {"level", "audience"}
            assert route.call_count == 2

    @respx.mock
    def test_process(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    _process_result(
                        assertions=[
                            {
                                "conceptId": "L_H",
                                "categoryId": "level",
                                "confidence": "certain",
                                "source": "parse",
                            }
                        ]
                    )
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.process("H")
        assert isinstance(result, ContextSchemeProcessResult)
        assert result.result.valid and result.result.rendered == "H"
        assert len(result.result.assertions) == 1
        body = json.loads(route.calls.last.request.content)
        assert body["marking"] == "H"
        assert "schemeId" not in body

    @respx.mock
    def test_process_sends_named_outputs_and_categories_and_omits_them_unset(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    _process_result(
                        renders={
                            "marking/short": {
                                "rendered": "H",
                                "assessment": _ASSESSMENT,
                            }
                        },
                        suggestionsFor={"level": {"suggestions": [], "warnings": []}},
                    )
                ),
                headers=_HDR,
            )
        )
        ctx = _connect()
        result = ctx.scheme.process(
            "H", outputs=["marking/short"], suggest_for=["level"]
        )
        body = json.loads(route.calls.last.request.content)
        assert body == {
            "marking": "H",
            "outputs": ["marking/short"],
            "suggestFor": ["level"],
        }
        assert set(result.result.renders) == {"marking/short"}
        assert result.result.suggestions_for is not None
        assert set(result.result.suggestions_for) == {"level"}

        ctx.scheme.process("H")
        body = json.loads(route.calls.last.request.content)
        assert body == {"marking": "H"}

    @respx.mock
    def test_process_sends_an_empty_output_list_rather_than_dropping_it(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        _connect().scheme.process("H", outputs=[])
        # An empty list is an answer, not an absence: it reaches the server.
        assert json.loads(route.calls.last.request.content) == {
            "marking": "H",
            "outputs": [],
        }

    @respx.mock
    def test_process_settles_typed_text_with_the_facts_already_chosen(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        _connect().scheme.process(
            "", assertions=[Assertion(categoryId="level", conceptId="H")]
        )
        assert json.loads(route.calls.last.request.content) == {
            "marking": "",
            "assertions": [
                {
                    "categoryId": "level",
                    "conceptId": "H",
                    "confidence": "certain",
                    "source": "parse",
                }
            ],
        }

    @respx.mock
    def test_process_reports_verdicts_as_the_server_sent_them(self):
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_process_result(valid=True, inputWasValid=False)),
                headers=_HDR,
            )
        )
        result = _connect().scheme.process("h").result
        assert result.valid is True
        assert result.input_was_valid is False

    @respx.mock
    def test_process_sends_parts_and_omits_it_unset(self):
        route = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        ctx = _connect()
        ctx.scheme.process("H//A", document=MarkingDocument(parts=["A"]))
        body = json.loads(route.calls.last.request.content)
        assert body["document"]["parts"] == ["A"]

        ctx.scheme.process("H//A")
        body = json.loads(route.calls.last.request.content)
        assert "parts" not in body

    @respx.mock
    def test_validate(self):
        route = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    _validate_result(
                        valid=False,
                        inputWasValid=False,
                        errors=[
                            {
                                "kind": "unmatched-token",
                                "id": "e1",
                                "message": "bad",
                                "didYouMean": [
                                    {"categoryId": "level", "conceptId": "HIGH"}
                                ],
                            }
                        ],
                        recognition={
                            "status": "partial",
                            "inputFormat": "marking/banner",
                            "role": "whole",
                            "scope": "marking",
                            "unmatched": [],
                        },
                    )
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.validate("H")
        assert isinstance(result, ContextSchemeValidateResult)
        assert result.result.valid is False and len(result.result.errors) == 1
        assert result.result.errors[0].did_you_mean[0].concept_id == "HIGH"
        assert result.result.recognition is not None
        assert result.result.recognition.input_format == "marking/banner"
        assert result.result.recognition.role == "whole"
        assert json.loads(route.calls.last.request.content) == {"marking": "H"}

    @respx.mock
    def test_validate_takes_facts_as_stated_without_text(self):
        route = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        _connect().scheme.validate(
            assertions=[Assertion(categoryId="level", conceptId="H")],
            role="whole",
        )
        # The route refuses a body that carries both, so facts go out alone.
        assert json.loads(route.calls.last.request.content) == {
            "assertions": [
                {
                    "categoryId": "level",
                    "conceptId": "H",
                    "confidence": "certain",
                    "source": "parse",
                }
            ],
            "role": "whole",
        }

    @pytest.mark.parametrize(
        "arguments",
        [
            {},
            {"marking": "H", "assertions": [Assertion(categoryId="l", conceptId="H")]},
        ],
        ids=["neither", "both"],
    )
    @respx.mock
    def test_validate_needs_exactly_one_of_text_or_facts(self, arguments):
        route = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        with pytest.raises(ValueError, match="exactly one of marking or assertions"):
            _connect().scheme.validate(**arguments)
        assert not route.called

    @respx.mock
    def test_validate_answers_no_authoring_members(self):
        # A server that sent the authoring answers on validate would not put
        # them on the reader's result.
        respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_validate_result(proposedFixes=[], renders={})),
                headers=_HDR,
            )
        )
        result = _connect().scheme.validate("H").result
        assert not hasattr(result, "proposed_fixes")
        assert not hasattr(result, "renders")

    @respx.mock
    def test_explain(self):
        route = respx.post(_ctx_url("scheme/explain")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    _trace(
                        entries=[
                            {
                                "stage": "infer",
                                "action": "add",
                                "detail": "Added STAFF.",
                                "ruleId": "high-needs-staff",
                            }
                        ]
                    )
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.explain(
            "H",
            assertions=[Assertion(categoryId="level", conceptId="H")],
            role="whole",
            output_format="marking/banner",
        )
        assert isinstance(result, ContextSchemeExplainResult)
        assert result.result.entries[0].rule_id == "high-needs-staff"
        assert result.result.rendered == "H"
        body = json.loads(route.calls.last.request.content)
        assert body["marking"] == "H"
        assert body["outputFormat"] == "marking/banner"
        assert body["role"] == "whole"
        assert body["assertions"][0]["conceptId"] == "H"

    @respx.mock
    def test_validate_sends_parts_and_omits_it_unset(self):
        route = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers=_HDR
            )
        )
        ctx = _connect()
        ctx.scheme.validate("H//A", document=MarkingDocument(parts=["A"]))
        body = json.loads(route.calls.last.request.content)
        assert body["document"]["parts"] == ["A"]

        ctx.scheme.validate("H//A")
        body = json.loads(route.calls.last.request.content)
        assert "parts" not in body

    @respx.mock
    def test_suggest(self):
        respx.post(_ctx_url("scheme/suggest")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "suggestions": [
                            {
                                "conceptId": "L_H",
                                "label": "H",
                                "categoryId": "level",
                                "description": "high",
                                "name": "High",
                                "kind": "concept",
                                "group": "",
                                "selected": False,
                                "order": 0,
                                "views": {"default": "H"},
                            }
                        ],
                        "warnings": [],
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.suggest("L")
        assert isinstance(result, ContextSchemeSuggestResult)
        assert len(result.result.suggestions) == 1
        assert result.result.suggestions[0].concept_id == "L_H"

    @respx.mock
    def test_aggregate(self):
        route = respx.post(_ctx_url("scheme/aggregate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_aggregate_result()),
                headers=_HDR,
            )
        )
        result = _connect().scheme.aggregate(["L", "H"])
        assert isinstance(result, ContextSchemeAggregateResult)
        assert result.result.rendered == "H"
        assert json.loads(route.calls.last.request.content)["markings"] == ["L", "H"]

    @respx.mock
    def test_aggregate_assertions(self):
        route = respx.post(_ctx_url("scheme/aggregate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_aggregate_result(rendered="HIGH")),
                headers=_HDR,
            )
        )
        result = _connect().scheme.aggregate_assertions(
            [
                [Assertion(conceptId="LOW", categoryId="level")],
                [
                    Assertion(conceptId="HIGH", categoryId="level"),
                    Assertion(conceptId="ORIG", categoryId="origin", value="ABCXYZ"),
                ],
            ],
            output_format="full",
            scope="portion",
        )
        assert isinstance(result, ContextSchemeAggregateResult)
        assert result.result.rendered == "HIGH"
        body = json.loads(route.calls.last.request.content)
        # The assertion-set path is mutually exclusive with `inputs`.
        assert "markings" not in body
        assert body["outputFormat"] == "full"
        assert body["scope"] == "portion"
        assert "format" not in body
        assert body["assertionSets"][1][1]["value"] == "ABCXYZ"

    @respx.mock
    def test_scan(self):
        route = respx.post(_ctx_url("scheme/scan")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "results": [
                            {
                                "marking": "H",
                                "span": {"start": 5, "end": 6},
                                "defaultOutputFormat": "marking/banner",
                                "proposedFixes": [],
                                "wrapped": False,
                                "role": "whole",
                                "validation": _validate_result(
                                    recognition={
                                        "status": "complete",
                                        "inputFormat": "marking/banner",
                                        "role": "whole",
                                        "scope": "marking",
                                        "unmatched": [],
                                    }
                                ),
                            }
                        ],
                        "unread": [],
                        "unmarked": [{"start": 0, "end": 4}],
                        "limits": {"status": "complete", "regionsFound": 1},
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.scan("doc H")
        # Without the rest of the document, the text is the whole document.
        assert "document" not in json.loads(route.calls.last.request.content)
        assert (
            isinstance(result, ContextSchemeScanResult)
            and len(result.result.results) == 1
            and result.result.results[0].marking == "H"
            # The whole point of the object: an empty list from a scan that
            # stopped early is not the same answer as a clean document.
            and result.result.limits.status == "complete"
        )
        match = result.result.results[0]
        # A region carries what validate answers for it, so the view it was
        # read as and its role are on the region without a second call.
        assert match.default_output_format == "marking/banner"
        assert match.validation.recognition is not None
        assert match.validation.recognition.input_format == match.default_output_format
        assert match.proposed_fixes == []
        assert [(s.start, s.end) for s in result.result.unmarked] == [(0, 4)]

    @respx.mock
    def test_scan_sends_the_markings_the_rest_of_the_document_carries(self):
        route = respx.post(_ctx_url("scheme/scan")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "results": [],
                        "unread": [],
                        "unmarked": [],
                        "limits": {"status": "complete", "regionsFound": 0},
                    }
                ),
                headers=_HDR,
            )
        )
        _connect().scheme.scan(
            "field text",
            document=ScanDocumentMarkings(whole=MarkingInput(marking="H"), parts=["L"]),
        )
        body = json.loads(route.calls.last.request.content)
        assert body["document"] == {"whole": {"marking": "H"}, "parts": ["L"]}
        # An empty parts list is a real answer: the document holds none.
        _connect().scheme.scan("field text", document=ScanDocumentMarkings(parts=[]))
        body = json.loads(route.calls.last.request.content)
        assert body["document"] == {"parts": []}

    @respx.mock
    def test_render_returns_named_envelope(self):
        assessment = {
            "emitted": [{"conceptId": "L_H", "categoryId": "level", "value": "HIGH"}],
            "omitted": [],
            "collapsed": [],
            "conflicts": [],
            "unrepresentable": [],
        }
        route = respx.post(_ctx_url("scheme/render")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope({"rendered": "LEVEL-HIGH", "assessment": assessment}),
                headers=_HDR,
            )
        )
        a = [
            Assertion(
                conceptId="L_H",
                categoryId="level",
                confidence="certain",
                source="parse",
            )
        ]
        rendered = _connect().scheme.render(
            a, output_format="banner", preservation="full"
        )
        assert isinstance(rendered, ContextSchemeRenderResult)
        assert rendered.result.rendered == "LEVEL-HIGH"
        assert (
            rendered.result.assessment.model_dump(by_alias=True, exclude_none=True)
            == assessment
        )
        body = json.loads(route.calls.last.request.content)
        assert body["assertions"][0]["conceptId"] == "L_H"
        assert body["outputFormat"] == "banner"
        assert body["preservation"] == "full"
        assert "schemeId" not in body

    @respx.mock
    def test_check_coverage(self):
        respx.post(_ctx_url("scheme/check-coverage")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "covered": False,
                        "missing": [],
                        "missingLabels": ["HIGH"],
                        "excess": [],
                        "excessLabels": [],
                        "rendered": "HIGH",
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.check_coverage(["HIGH"], "HIGH/CTRL-A")
        assert (
            isinstance(result, ContextSchemeCoverageResult)
            and result.result.covered is False
            and result.result.missing_labels == ["HIGH"]
            and result.result.excess_labels == []
        )

    @respx.mock
    def test_describe_concept_uses_get_with_params(self):
        route = respx.get(_ctx_url("scheme/describe-concept")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "conceptId": "L_H",
                        "categoryId": "level",
                        "name": "High",
                        "lines": ["High"],
                        "definition": "the high level",
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.describe_concept("L_H", "level")
        assert (
            isinstance(result, ContextSchemeConceptDescriptionResult)
            and result.result.name == "High"
            and result.result.lines == ["High"]
        )
        req = route.calls.last.request
        assert req.method == "GET"
        assert req.url.params["conceptId"] == "L_H"
        assert req.url.params["categoryId"] == "level"

    @respx.mock
    def test_render_rejects_a_response_missing_required_fields(self):
        respx.post(_ctx_url("scheme/render")).mock(
            return_value=httpx.Response(
                200, json={"rendered": "LEVEL-HIGH"}, headers=_HDR
            )
        )
        a = [
            Assertion(
                conceptId="L_H",
                categoryId="level",
                confidence="certain",
                source="parse",
            )
        ]
        with pytest.raises(MalformedResponseError) as raised:
            _connect().scheme.render(a)
        assert raised.value.path == "$.resolution"

    @respx.mock
    def test_render_rejects_non_object_response(self):
        respx.post(_ctx_url("scheme/render")).mock(
            return_value=httpx.Response(200, json=42, headers=_HDR)
        )
        a = [
            Assertion(
                conceptId="L_H",
                categoryId="level",
                confidence="certain",
                source="parse",
            )
        ]
        with pytest.raises(MalformedResponseError) as raised:
            _connect().scheme.render(a)
        assert raised.value.path == "$"

    @respx.mock
    def test_render_assertion_value_forwarded(self):
        # Assertion with non-None value; exercises the _assertion_to_wire value branch.
        route = respx.post(_ctx_url("scheme/render")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "rendered": "H",
                        "assessment": {
                            "emitted": [],
                            "omitted": [],
                            "collapsed": [],
                            "conflicts": [],
                            "unrepresentable": [],
                        },
                    }
                ),
                headers=_HDR,
            )
        )
        a = [
            Assertion(
                conceptId="L_H",
                categoryId="level",
                confidence="certain",
                source="parse",
                value="H",
            )
        ]
        _connect().scheme.render(a)
        body = json.loads(route.calls.last.request.content)
        assert body["assertions"][0]["value"] == "H"

    @respx.mock
    def test_render_full_preservation_refusal_stays_typed(self):
        respx.post(_ctx_url("scheme/render")).mock(
            return_value=httpx.Response(
                400,
                json={
                    "message": "The output cannot preserve every assertion.",
                    "code": "INVALID_INPUT",
                    "detail": {"field": "/preservation"},
                },
                headers=_HDR,
            )
        )
        assertion = Assertion(
            conceptId="AUTH-X",
            categoryId="authority",
            confidence="certain",
            source="parse",
            value="A&B",
        )
        with pytest.raises(EzClassifyClientError) as caught:
            _connect().scheme.render([assertion], preservation="full")
        assert caught.value.status_code == 400
        assert caught.value.code == "INVALID_INPUT"
        assert caught.value.detail.field == "/preservation"

    @respx.mock
    def test_describe_concept_with_view_param(self):
        route = respx.get(_ctx_url("scheme/describe-concept")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "conceptId": "L_H",
                        "categoryId": "level",
                        "name": "High",
                        "lines": [],
                        "definition": "",
                    }
                ),
                headers=_HDR,
            )
        )
        _connect().scheme.describe_concept("L_H", "level", view="default")
        assert route.calls.last.request.url.params["view"] == "default"

    @respx.mock
    def test_diff(self):
        respx.post(_ctx_url("scheme/diff")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "added": [
                            {
                                "conceptId": "A",
                                "categoryId": "c",
                                "confidence": "certain",
                                "source": "parse",
                            }
                        ],
                        "removed": [],
                        "common": [],
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.diff("A", "B")
        assert isinstance(result, ContextSchemeDiffResult)
        assert len(result.result.added) == 1

    @respx.mock
    def test_notices(self):
        respx.post(_ctx_url("scheme/notices")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    [
                        {
                            "conceptId": "INT",
                            "conceptName": "Internal Handling",
                            "type": "handling",
                            "text": "controlled",
                            "required": True,
                        }
                    ]
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.notices([])
        assert (
            isinstance(result, ContextSchemeNoticesResult)
            and len(result.result) == 1
            and result.result[0].required
            and result.result[0].type == "handling"
        )

    @respx.mock
    def test_process_carries_the_collected_notices(self):
        """A processed marking answers with its notices, so no second call is needed."""
        notice = {
            "conceptId": "INT",
            "conceptName": "Internal Handling",
            "type": "handling",
            "text": "controlled",
            "required": True,
        }
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_process_result(notices=[notice])),
                headers=_HDR,
            )
        )
        result = _connect().scheme.process("H")
        assert len(result.result.notices) == 1
        assert result.result.notices[0].concept_id == "INT"

    @respx.mock
    def test_aggregate_carries_the_collected_notices(self):
        """The aggregate result collects notices the same way, on the same field."""
        respx.post(_ctx_url("scheme/aggregate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    _aggregate_result(
                        notices=[
                            {
                                "conceptId": "INT",
                                "conceptName": "Internal Handling",
                                "type": "handling",
                                "text": "controlled",
                                "required": False,
                            }
                        ]
                    )
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.aggregate(["L", "H"])
        assert len(result.result.notices) == 1
        assert result.result.notices[0].required is False

    @respx.mock
    def test_view(self):
        route = respx.get(_ctx_url("scheme/view")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "id": "s",
                        "name": "Scheme",
                        "description": "d",
                        "categories": [
                            {
                                "id": "level",
                                "label": "Level",
                                "items": [_concept_view(id="H")],
                            }
                        ],
                        "uncategorized": [],
                        "vocabulary": {
                            "concept": {"singular": "item", "plural": "items"}
                        },
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().scheme.view()
        assert isinstance(result, ContextSchemeViewResult)
        assert result.result.name == "Scheme"
        assert (
            len(result.result.categories) == 1
            and result.result.categories[0].label == "Level"
            and len(result.result.categories[0].items) == 1
        )
        assert result.result.vocabulary["concept"].singular == "item"
        assert result.result.vocabulary["concept"].plural == "items"
        assert route.calls.last.request.content == b""


_SUMMARY_BODY = {
    "id": "levels",
    "version": "1.0.0",
    "name": "Levels",
    "description": "d",
    "roleAware": False,
    "hasParts": True,
    "hasWholeCategoryRequirements": False,
    "referenceSurfaceLabel": {"singular": "Handbook", "plural": "Handbooks"},
    # `embeddedMarking` is omitted, which is how the contract says a scheme
    # declares that inline marking is off.
    "defaultOutputFormat": "banner",
}

_GRAMMAR_BODY = {"caseSensitive": False, "stripWhitespace": True}


class TestSchemeResources:
    """The eight context-scoped scheme resource routes.

    Seven answer with the bare resource; only apply-preset is enveloped,
    because only apply-preset runs a marking through the scheme.
    """

    @respx.mock
    def test_summary_reads_the_bare_resource(self):
        route = respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(
                200,
                json={
                    "id": "levels",
                    "version": "1.0.0",
                    "name": "Levels",
                    "description": "d",
                    "roleAware": False,
                    "hasParts": True,
                    "hasWholeCategoryRequirements": True,
                    "referenceSurfaceLabel": {
                        "singular": "Handbook",
                        "plural": "Handbooks",
                    },
                    "embeddedMarking": [
                        {"pattern": "\\(([^)]+)\\)", "template": "({marking}) "}
                    ],
                    "defaultOutputFormat": "banner",
                    "defaultPartOutputFormat": "portion",
                    "defaultWholeOutputFormat": "banner",
                },
                headers=_HDR,
            )
        )
        summary = _connect().scheme.summary()
        assert route.calls.last.request.method == "GET"
        assert route.calls.last.request.url.path == f"/v1/ctx/{_CTX}/{_VER}/scheme"
        assert "scheme" not in route.calls.last.request.url.params
        # Flat, not enveloped: no "result" wrapper to unwrap.
        assert summary.id == "levels"
        assert summary.has_parts is True
        assert summary.has_whole_category_requirements is True
        assert summary.default_output_format == "banner"
        assert summary.default_part_output_format == "portion"
        assert summary.default_whole_output_format == "banner"
        assert summary.reference_surface_label.singular == "Handbook"
        # A list of embedded marking styles.
        assert summary.embedded_marking is not None
        assert summary.embedded_marking[0].template == "({marking}) "

    @respx.mock
    def test_summary_decodes_has_parts_false(self):
        respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(
                200, json={**_SUMMARY_BODY, "hasParts": False}, headers=_HDR
            )
        )
        assert _connect().scheme.summary().has_parts is False

    @respx.mock
    def test_summary_without_has_parts_is_malformed(self):
        body = {k: v for k, v in _SUMMARY_BODY.items() if k != "hasParts"}
        respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(200, json=body, headers=_HDR)
        )
        with pytest.raises(MalformedResponseError) as caught:
            _connect().scheme.summary()
        assert caught.value.path == "$.hasParts"

    @respx.mock
    def test_summary_reads_the_scheme_documents_own_whole_marking(self):
        route = respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(
                200, json={**_SUMMARY_BODY, "marking": "HIGH"}, headers=_HDR
            )
        )
        assert _connect().scheme.summary().marking == "HIGH"
        # Absent when the scheme document declares none.
        route.mock(return_value=httpx.Response(200, json=_SUMMARY_BODY, headers=_HDR))
        assert _connect().scheme.summary().marking is None

    @respx.mock
    def test_concepts(self):
        route = respx.get(_ctx_url("scheme/concepts")).mock(
            return_value=httpx.Response(200, json=[_full_concept_view()], headers=_HDR)
        )
        concepts = _connect().scheme.concepts()
        assert (
            route.calls.last.request.url.path
            == f"/v1/ctx/{_CTX}/{_VER}/scheme/concepts"
        )
        assert route.calls.last.request.url.query == b""
        assert isinstance(concepts[0], ConceptView)
        assert len(concepts) == 1 and concepts[0].name == "High"
        assert concepts[0].views == {"default": "High"}
        assert concepts[0].definition == "The high level."
        assert concepts[0].guidance == "Use sparingly."
        assert concepts[0].rules_referencing == ["H needs STAFF."]
        assert concepts[0].text_input is not None
        assert concepts[0].text_input.label == "Name"

    @respx.mock
    def test_scheme_rows_parse_with_the_optional_fields_omitted(self):
        """These fields are optional in the contract, so a row may omit them.

        A scheme that declares no ranks, no scopes, no grouping members and no
        deprecations sends none of those keys, and the row must still validate.
        """
        respx.get(_ctx_url("scheme/concepts")).mock(
            return_value=httpx.Response(200, json=[_concept_view()], headers=_HDR)
        )
        respx.get(_ctx_url("scheme/categories")).mock(
            return_value=httpx.Response(200, json=[_category_view()], headers=_HDR)
        )
        respx.get(_ctx_url("scheme/formats")).mock(
            return_value=httpx.Response(200, json=[_format_view()], headers=_HDR)
        )
        client = _connect()

        concept = client.scheme.concepts()[0]
        assert concept.rank is None
        assert concept.members is None and concept.scopes is None
        assert concept.deprecated is None and concept.definition is None
        assert concept.text_input is None

        category = client.scheme.categories()[0]
        assert category.required is False and category.single is None
        assert category.scopes is None and category.position is None
        assert category.hierarchy_root is None

        assert client.scheme.formats()[0].category_separators is None

    @respx.mock
    def test_categories(self):
        route = respx.get(_ctx_url("scheme/categories")).mock(
            return_value=httpx.Response(200, json=[_full_category_view()], headers=_HDR)
        )
        categories = _connect().scheme.categories()
        assert (
            route.calls.last.request.url.path
            == f"/v1/ctx/{_CTX}/{_VER}/scheme/categories"
        )
        assert isinstance(categories[0], CategoryView)
        assert categories[0].label == "Level" and categories[0].required is True
        assert categories[0].position == 1
        assert categories[0].sort == ["position", "alphabetical"]

    @respx.mock
    def test_formats(self):
        route = respx.get(_ctx_url("scheme/formats")).mock(
            return_value=httpx.Response(
                200,
                json=[
                    {
                        "id": "banner",
                        "surface": "whole",
                        "categoryOrder": ["level"],
                        "separator": "/",
                        "mode": "block",
                        "categorySeparators": {"control": "//"},
                    },
                    {
                        "id": "sensitivity/short",
                        "surface": "sensitivity",
                        "outputView": "short",
                        "defaultFor": ["part"],
                        "role": "part",
                        "mode": "inline",
                        "separator": " // ",
                        "categoryOrder": ["level", "sharing"],
                    },
                ],
                headers=_HDR,
            )
        )
        formats = _connect().scheme.formats()
        assert (
            route.calls.last.request.url.path == f"/v1/ctx/{_CTX}/{_VER}/scheme/formats"
        )
        assert formats[0].mode == "block"
        assert formats[0].category_separators == {"control": "//"}
        # A format with no view carries none of the view's members.
        assert formats[0].output_view is None
        assert formats[0].default_for is None and formats[0].role is None
        view = formats[1]
        assert view.id == "sensitivity/short"
        assert view.output_view == "short"
        assert view.default_for == ["part"]
        assert view.role == "part"

    @respx.mock
    def test_scopes(self):
        respx.get(_ctx_url("scheme/scopes")).mock(
            return_value=httpx.Response(
                200,
                json=[
                    {"id": "doc", "label": "Document"},
                    {"id": "portion", "label": "Portion"},
                ],
                headers=_HDR,
            )
        )
        scopes = _connect().scheme.scopes()
        # An array, not a map: the declaration order is the order a selector
        # offers them in, and a JSON object does not carry order.
        assert all(isinstance(scope, SchemeScope) for scope in scopes)
        assert [scope.id for scope in scopes] == ["doc", "portion"]
        assert scopes[0].label == "Document"

    @respx.mock
    def test_a_scheme_that_declares_no_scopes_answers_an_empty_list(self):
        respx.get(_ctx_url("scheme/scopes")).mock(
            return_value=httpx.Response(200, json=[], headers=_HDR)
        )
        assert _connect().scheme.scopes() == []

    @respx.mock
    def test_label_presets(self):
        route = respx.get(_ctx_url("scheme/label-presets")).mock(
            return_value=httpx.Response(
                200,
                json=[_label_preset_view()],
                headers=_HDR,
            )
        )
        presets = _connect().scheme.label_presets()
        assert (
            route.calls.last.request.url.path
            == f"/v1/ctx/{_CTX}/{_VER}/scheme/label-presets"
        )
        # Presets belong to the primary scheme: no selector rides along.
        assert route.calls.last.request.url.query == b""
        assert isinstance(presets[0], LabelPresetView)
        assert presets[0].id == "default-label" and presets[0].scope == "doc"

    @respx.mock
    def test_empty_preset_list_is_returned_as_is(self):
        respx.get(_ctx_url("scheme/label-presets")).mock(
            return_value=httpx.Response(200, json=[], headers=_HDR)
        )
        assert _connect().scheme.label_presets() == []

    @respx.mock
    def test_apply_preset_is_enveloped(self):
        route = respx.post(_ctx_url("scheme/apply-preset")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result(rendered="HIGH")), headers=_HDR
            )
        )
        result = _connect().scheme.apply_preset("default-label")
        assert route.calls.last.request.method == "POST"
        assert (
            route.calls.last.request.url.path
            == f"/v1/ctx/{_CTX}/{_VER}/scheme/apply-preset"
        )
        assert json.loads(route.calls.last.request.content) == {
            "presetId": "default-label"
        }
        assert route.calls.last.request.url.query == b""
        # Unlike the seven reads, this one comes back in the standard context
        # operation envelope, so the marking is under .result.
        assert isinstance(result, ContextSchemeValidateResult)
        assert result.result.rendered == "HIGH"
        assert result.resolution.resolved_version == "9.9.9"

    @respx.mock
    def test_apply_preset_forwards_output_format(self):
        route = respx.post(_ctx_url("scheme/apply-preset")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        _connect().scheme.apply_preset("default-label", output_format="portion")
        assert json.loads(route.calls.last.request.content) == {
            "presetId": "default-label",
            "outputFormat": "portion",
        }

    @respx.mock
    def test_apply_preset_rejects_blank_preset_id(self):
        route = respx.post(_ctx_url("scheme/apply-preset")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        with pytest.raises(ValueError):
            _connect().scheme.apply_preset("  ")
        assert not route.called

    @respx.mock
    def test_array_resource_rejects_an_object_body(self):
        respx.get(_ctx_url("scheme/concepts")).mock(
            return_value=httpx.Response(200, json={"concepts": []}, headers=_HDR)
        )
        with pytest.raises(MalformedResponseError, match="expected a JSON array"):
            _connect().scheme.concepts()

    @respx.mock
    def test_array_resource_rejects_non_object_items(self):
        respx.get(_ctx_url("scheme/formats")).mock(
            return_value=httpx.Response(200, json=["banner"], headers=_HDR)
        )
        with pytest.raises(MalformedResponseError) as raised:
            _connect().scheme.formats()
        assert raised.value.path == "$[0]"

    @respx.mock
    def test_object_resource_rejects_an_array_body(self):
        respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(200, json=[], headers=_HDR)
        )
        with pytest.raises(MalformedResponseError, match="expected a JSON object"):
            _connect().scheme.summary()

    @respx.mock
    def test_resource_read_surfaces_a_404(self):
        respx.get(_ctx_url("scheme/concepts")).mock(
            return_value=httpx.Response(404, json={"error": "no such concept"})
        )
        with pytest.raises(EzClassifyClientError) as failure:
            _connect().scheme.concepts()
        assert failure.value.status_code == 404

    @respx.mock
    def test_resource_read_refreshes_the_resolved_version(self):
        respx.get(_ctx_url("scheme")).mock(
            return_value=httpx.Response(
                200,
                json=_SUMMARY_BODY,
                headers={"X-EzClassify-Resolved-Version": "3.1.4"},
            )
        )
        ctx = _connect()
        ctx.scheme.summary()
        assert ctx.resolved_version == "3.1.4"


_FACT = Assertion(categoryId="level", conceptId="H")

# Every public call a scheme view makes, with the route it reaches. The view
# picks the scheme, so each one must carry the view's key; the coverage
# test below keeps a new operation from joining CtxScheme without a row here.
_SCHEME_VIEW_CALLS = {
    "process": ("POST", "scheme/process", lambda s: s.process("H")),
    "validate": ("POST", "scheme/validate", lambda s: s.validate("H")),
    "explain": ("POST", "scheme/explain", lambda s: s.explain("H")),
    "suggest": ("POST", "scheme/suggest", lambda s: s.suggest("H//")),
    "suggest_for_categories": (
        "POST",
        "scheme/suggest-for-categories",
        lambda s: s.suggest_for_categories([_FACT], ["level"]),
    ),
    "aggregate": ("POST", "scheme/aggregate", lambda s: s.aggregate(["H"])),
    "aggregate_assertions": (
        "POST",
        "scheme/aggregate",
        lambda s: s.aggregate_assertions([[_FACT]]),
    ),
    "scan": ("POST", "scheme/scan", lambda s: s.scan("text H")),
    "render": ("POST", "scheme/render", lambda s: s.render([_FACT])),
    "check_coverage": (
        "POST",
        "scheme/check-coverage",
        lambda s: s.check_coverage(["L"], "H"),
    ),
    "describe_concept": (
        "GET",
        "scheme/describe-concept",
        lambda s: s.describe_concept("H", "level"),
    ),
    "diff": ("POST", "scheme/diff", lambda s: s.diff("H", "L")),
    "notices": ("POST", "scheme/notices", lambda s: s.notices([_FACT])),
    "view": ("GET", "scheme/view", lambda s: s.view()),
    "summary": ("GET", "scheme", lambda s: s.summary()),
    "concepts": ("GET", "scheme/concepts", lambda s: s.concepts()),
    "categories": ("GET", "scheme/categories", lambda s: s.categories()),
    "formats": ("GET", "scheme/formats", lambda s: s.formats()),
    "scopes": ("GET", "scheme/scopes", lambda s: s.scopes()),
    "label_presets": ("GET", "scheme/label-presets", lambda s: s.label_presets()),
    "apply_preset": (
        "POST",
        "scheme/apply-preset",
        lambda s: s.apply_preset("default-label"),
    ),
}


def _request_made_by(invoke) -> httpx.Request:
    """Run one call against a server that answers everything, return its request.

    The stub's empty body fails most result models; only the request matters.
    """
    with respx.mock(base_url=_BASE, assert_all_called=False) as router:
        catch_all = router.route().mock(
            return_value=httpx.Response(200, json={}, headers=_HDR)
        )
        with EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            try:
                invoke(ctx)
            except MalformedResponseError:
                pass
    assert catch_all.call_count == 1
    return catch_all.calls.last.request


class TestSchemes:
    """A Context's non-primary schemes are reached by key, through ``ctx.schemes``."""

    def test_every_scheme_operation_has_a_view_case(self):
        public = {
            name
            for name in vars(CtxScheme)
            if not name.startswith("_") and callable(getattr(CtxScheme, name))
        }
        assert public == set(_SCHEME_VIEW_CALLS)

    def test_the_collection_only_gets(self):
        public = {name for name in vars(CtxSchemes) if not name.startswith("_")}
        assert public == {"get"}

    @pytest.mark.parametrize("name", sorted(_SCHEME_VIEW_CALLS))
    def test_a_view_sends_its_key_on_every_call(self, name):
        method, route, invoke = _SCHEME_VIEW_CALLS[name]
        request = _request_made_by(lambda ctx: invoke(ctx.schemes.get("source-side")))
        assert request.method == method
        assert request.url.path == f"/v1/ctx/{_CTX}/{_VER}/{route}"
        assert request.url.params.get_list("scheme") == ["source-side"]

    @pytest.mark.parametrize("name", sorted(_SCHEME_VIEW_CALLS))
    def test_the_primary_view_sends_no_key(self, name):
        _, _, invoke = _SCHEME_VIEW_CALLS[name]
        request = _request_made_by(lambda ctx: invoke(ctx.scheme))
        assert "scheme" not in request.url.params

    def test_the_key_rides_beside_an_operations_own_query(self):
        request = _request_made_by(
            lambda ctx: ctx.schemes.get("source-side").describe_concept(
                "H", "level", view="short"
            )
        )
        assert dict(request.url.params) == {
            "conceptId": "H",
            "categoryId": "level",
            "view": "short",
            "scheme": "source-side",
        }

    def test_the_key_is_sent_as_given_and_encoded(self):
        request = _request_made_by(
            lambda ctx: ctx.schemes.get("source & side").summary()
        )
        assert request.url.params["scheme"] == "source & side"
        assert b"scheme=source+%26+side" in request.url.query

    def test_views_are_kept_per_key(self):
        ctx = EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER)
        source = ctx.schemes.get("source-side")
        assert ctx.schemes.get("source-side") is source
        assert ctx.schemes.get("target-side") is not source
        assert source is not ctx.scheme
        ctx.close()

    @pytest.mark.parametrize("key", ["", "   ", None, 3])
    @respx.mock
    def test_a_blank_key_is_refused_before_any_request(self, key):
        route = respx.route().mock(return_value=httpx.Response(200, json={}))
        ctx = EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(ValueError):
            ctx.schemes.get(key)
        assert not route.called

    @respx.mock
    def test_a_key_the_context_does_not_hold_raises_and_never_reaches_the_primary(
        self,
    ):
        unknown = respx.post(
            _ctx_url("scheme/validate"), params={"scheme": "not-here"}
        ).mock(
            return_value=httpx.Response(
                404,
                json={
                    "error": "scheme not-here is not held by this context",
                    "code": "scheme_not_found",
                },
            )
        )
        primary = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        ctx = EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER)
        view = ctx.schemes.get("not-here")
        # Getting the view asks nothing: the server is the authority on keys.
        assert unknown.call_count == 0
        with pytest.raises(EzClassifyClientError) as failure:
            view.validate("H")
        assert failure.value.status_code == 404
        assert failure.value.code == "scheme_not_found"
        assert unknown.call_count == 1
        assert not primary.called
        # The refusal is not cached either: the next call asks again.
        with pytest.raises(EzClassifyClientError):
            view.validate("H")
        assert unknown.call_count == 2
        assert not primary.called
        ctx.close()

    @respx.mock
    def test_answers_are_cached_per_key(self):
        route = respx.post(_ctx_url("scheme/validate")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_validate_result()), headers=_HDR
            )
        )
        ctx = EzClassifyContext(_BASE, context_id=_CTX, context_version=_VER)
        ctx.scheme.validate("H")
        ctx.schemes.get("source-side").validate("H")
        ctx.schemes.get("target-side").validate("H")
        assert route.call_count == 3
        keys = [call.request.url.params.get("scheme") for call in route.calls]
        assert keys == [None, "source-side", "target-side"]

        # Each scheme's answer is then held under its own key.
        ctx.scheme.validate("H")
        ctx.schemes.get("source-side").validate("H")
        ctx.schemes.get("target-side").validate("H")
        assert route.call_count == 3
        ctx.close()


class TestGuide:
    @respx.mock
    def test_scan(self):
        route = respx.post(_ctx_url("guide/scan")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    [
                        {
                            "rule": _rule("guide", "g1"),
                            "name": "Rule",
                            "outcome": {"rendered": "H"},
                            "matchedKeywords": ["secret"],
                            "spans": [
                                {"label": "secret", "span": {"start": 0, "end": 6}}
                            ],
                            "guideId": "g1",
                        }
                    ]
                ),
                headers=_HDR,
            )
        )
        result = _connect().guide.scan("secret", "g1")
        assert (
            isinstance(result, ContextGuideScanResult)
            and len(result.result) == 1
            and result.result[0].rule.rule_id == "r1"
        )
        assert "schemeId" not in json.loads(route.calls.last.request.content)

    @respx.mock
    def test_evaluate(self):
        route = respx.post(_ctx_url("guide/evaluate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "targets": [
                            {
                                "scheme": _artifact("scheme", "s"),
                                "rendered": "H",
                                "effectiveMarkings": ["H"],
                            }
                        ],
                        "selectedRules": [
                            {
                                "rule": _rule("guide", "g1"),
                                "name": "Rule",
                                "outcome": {"rendered": "H"},
                            }
                        ],
                        "activeComputedRules": [],
                        "breakdown": [],
                        "contributingBreakdown": [],
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().guide.evaluate("g1", "r1")
        assert isinstance(result, ContextGuideEvaluationResult)
        assert result.result.targets[0].rendered == "H"
        body = json.loads(route.calls.last.request.content)
        assert body == {"selections": [{"guideId": "g1", "ruleIds": ["r1"]}]}

    @respx.mock
    def test_evaluate_many(self):
        route = respx.post(_ctx_url("guide/evaluate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "targets": [
                            {
                                "scheme": _artifact("scheme", "s"),
                                "rendered": "H",
                                "effectiveMarkings": ["H"],
                            }
                        ],
                        "selectedRules": [],
                        "activeComputedRules": [],
                        "breakdown": [],
                        "contributingBreakdown": [],
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().guide.evaluate_many(
            GuideSelection(guide_id="g1", rule_ids=["r2"]),
            GuideSelection(guide_id="g2", rule_ids=["r2"]),
        )
        assert result.result.targets[0].rendered == "H"
        assert json.loads(route.calls.last.request.content) == {
            "selections": [
                {"guideId": "g1", "ruleIds": ["r2"]},
                {"guideId": "g2", "ruleIds": ["r2"]},
            ]
        }

    @respx.mock
    def test_evaluate_many_sends_a_blank_guide_as_given(self):
        route = respx.post(_ctx_url("guide/evaluate")).mock(
            return_value=httpx.Response(
                404,
                json={
                    "message": "Guide not found",
                    "code": "NOT_FOUND",
                    "detail": {"resource": {"kind": "guide", "id": "g1"}},
                },
                headers={_COMPOSITION: _FIRST},
            )
        )
        with pytest.raises(GuideNotFoundError):
            _connect().guide.evaluate_many(GuideSelection(guide_id=" ", rule_ids=[""]))
        assert json.loads(route.calls.last.request.content) == {
            "selections": [{"guideId": " ", "ruleIds": [""]}]
        }

    @pytest.mark.parametrize("guide_id", ["no-such-guide", ""])
    @respx.mock
    def test_an_unknown_or_blank_guide_view_reaches_the_server_and_keeps_the_cache(
        self, guide_id
    ):
        _describe_route()
        process = respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(
                200, json=_envelope(_process_result()), headers={_COMPOSITION: _FIRST}
            )
        )
        view = respx.get(_ctx_url("guide/view")).mock(
            return_value=httpx.Response(
                404,
                json={
                    "message": "Guide not found",
                    "code": "NOT_FOUND",
                    "detail": {"resource": {"kind": "guide", "id": "g1"}},
                },
                headers={_COMPOSITION: _FIRST},
            )
        )
        with connect_context(_BASE, context_id=_CTX, context_version=_VER) as ctx:
            ctx.scheme.process("H")
            for _ in range(2):
                with pytest.raises(GuideNotFoundError):
                    ctx.guide.view(guide_id)
            ctx.scheme.process("H")
        assert view.call_count == 2
        assert [c.request.url.params["guideId"] for c in view.calls] == [guide_id] * 2
        assert process.call_count == 1

    @respx.mock
    def test_view(self):
        route = respx.get(_ctx_url("guide/view")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "id": "g1",
                        "name": "Guide",
                        "description": "",
                        "categories": [],
                        "uncategorized": [_guide_rule_view("r1")],
                        "vocabulary": {
                            "rule": {"singular": "entry", "plural": "entries"}
                        },
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().guide.view("g1")
        assert (
            isinstance(result, ContextGuideViewResult)
            and result.result.name == "Guide"
            and len(result.result.uncategorized) == 1
        )
        assert result.result.vocabulary["rule"].singular == "entry"
        assert result.result.vocabulary["rule"].plural == "entries"
        request = route.calls.last.request
        assert request.url.params["guideId"] == "g1"
        assert request.content == b""

    @respx.mock
    def test_view_without_a_guide_id_names_none(self):
        route = respx.get(_ctx_url("guide/view")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "id": "g1",
                        "name": "Guide",
                        "description": "",
                        "categories": [],
                        "uncategorized": [],
                    }
                ),
                headers=_HDR,
            )
        )
        _connect().guide.view()
        assert route.calls.last.request.url.query == b""

    @respx.mock
    def test_views_are_cached_per_guide(self):
        body = {"id": "g", "name": "G", "description": "", "categories": []}
        route = respx.get(_ctx_url("guide/view")).mock(
            return_value=httpx.Response(
                200, json=_envelope({**body, "uncategorized": []}), headers=_HDR
            )
        )
        with _connect() as ctx:
            ctx.guide.view("g1")
            ctx.guide.view("g1")
            ctx.guide.view("g2")
        assert route.call_count == 2

    @respx.mock
    def test_view_reads_the_guide_documents_own_whole_marking(self):
        view = {"id": "g1", "name": "Guide", "description": "", "categories": []}
        route = respx.get(_ctx_url("guide/view")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope({**view, "uncategorized": [], "marking": "HIGH"}),
                headers=_HDR,
            )
        )
        assert _connect().guide.view("g1").result.marking == "HIGH"
        # Absent when the guide document declares none.
        route.mock(
            return_value=httpx.Response(
                200, json=_envelope({**view, "uncategorized": []}), headers=_HDR
            )
        )
        assert _connect().guide.view("g1").result.marking is None


class TestAccess:
    @respx.mock
    def test_check_omits_scheme_id_uses_user_attributes(self):
        route = respx.post(_ctx_url("access/check")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "granted": True,
                        "rules": [_access_result()],
                        "warnings": [],
                    }
                ),
                headers=_HDR,
            )
        )
        a = [
            Assertion(
                conceptId="L_H",
                categoryId="level",
                confidence="certain",
                source="parse",
            )
        ]
        result = _connect().access.check(a, {"clearance": "HIGH"})
        assert (
            isinstance(result, ContextAccessDecisionResult)
            and result.result.granted
            and len(result.result.rules) == 1
        )
        body = json.loads(route.calls.last.request.content)
        assert "userAttributes" in body and "assertions" in body
        assert "schemeId" not in body and "scheme_id" not in body

    @respx.mock
    def test_check_preserves_all_populated_assertion_fields(self):
        # Every populated assertion field must reach the server on the ctx
        # surface, so a substitution the engine recorded can be explained from
        # transported assertions. The ctx serializer must match the client one.
        route = respx.post(_ctx_url("access/check")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope({"granted": False, "rules": [], "warnings": []}),
                headers=_HDR,
            )
        )
        a = [
            Assertion(
                conceptId="L_H",
                categoryId="level",
                confidence="certain",
                source="parse",
                replacedConceptId="L_OLD",
            )
        ]
        _connect().access.check(a, {"clearance": "HIGH"})
        wire = json.loads(route.calls.last.request.content)["assertions"][0]
        assert wire["replacedConceptId"] == "L_OLD"
        assert wire["source"] == "parse"

    @respx.mock
    def test_check_by_marking(self):
        route = respx.post(_ctx_url("access/check")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope({"granted": False, "rules": [], "warnings": []}),
                headers=_HDR,
            )
        )
        result = _connect().access.check_by_marking("HIGH/I", {"clearance": "team-a"})
        assert result.result.granted is False
        body = json.loads(route.calls.last.request.content)
        assert body["marking"] == "HIGH/I" and "schemeId" not in body

    @respx.mock
    def test_describe_requirements(self):
        respx.post(_ctx_url("access/describe-requirements")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(
                    {
                        "marking": "HIGH/I",
                        "assertions": [
                            {
                                "assertion": {
                                    "categoryId": "level",
                                    "conceptId": "high",
                                    "source": "parse",
                                    "confidence": "certain",
                                },
                                "display": "HIGH",
                            }
                        ],
                        "access": _artifact("access", "ap"),
                        "scheme": _artifact("scheme", "s"),
                        "appliedRules": [_rule("access", "ap")],
                        "rules": [],
                        "combinedRequirementText": "internal only",
                        "combinedAttributesNeeded": ["team"],
                        "lines": [],
                    }
                ),
                headers=_HDR,
            )
        )
        result = _connect().access.describe_requirements("HIGH/I")
        assert isinstance(result, ContextAccessRequirementsResult)
        assert result.result.combined_attributes_needed == ["team"]
        assert result.result.assertions[0].assertion.concept_id == "high"
        assert result.result.assertions[0].display == "HIGH"

    @respx.mock
    def test_rules(self):
        rule = {
            "rule": _rule("access", "ap"),
            "access": _artifact("access", "ap"),
            "scheme": _artifact("scheme", "s"),
            "name": "Internal",
            "requirementText": "internal only",
            "attributesNeeded": ["team"],
            "dependsOn": [],
            "overrides": [],
            "lines": [],
        }
        route = respx.get(_ctx_url("access/rules")).mock(
            return_value=httpx.Response(200, json={"rules": [rule]}, headers=_HDR)
        )
        result = _connect().access.rules()
        assert isinstance(result, AccessRules)
        assert result.rules[0].name == "Internal"
        assert route.called

    @respx.mock
    def test_rules_reads_the_policy_documents_own_whole_marking(self):
        route = respx.get(_ctx_url("access/rules")).mock(
            return_value=httpx.Response(
                200, json={"rules": [], "marking": "HIGH"}, headers=_HDR
            )
        )
        assert _connect().access.rules().marking == "HIGH"
        # Absent when the policy document declares none.
        route.mock(return_value=httpx.Response(200, json={"rules": []}, headers=_HDR))
        assert _connect().access.rules().marking is None


class TestCrosswalk:
    @respx.mock
    def test_describe_reads_the_flat_inventory(self):
        crosswalk = {
            "id": "a-to-b",
            "version": "1.0.0",
            "name": "A to B",
            "source": "a",
            "target": "b",
            "mappings": [],
            "selections": [],
        }
        route = respx.get(_ctx_url("crosswalk/describe")).mock(
            return_value=httpx.Response(
                200, json={"crosswalks": [crosswalk]}, headers=_HDR
            )
        )
        result = _connect().crosswalk.describe()
        assert isinstance(result, CrosswalkDescription)
        assert [
            row.model_dump(by_alias=True, exclude_none=True)
            for row in result.crosswalks
        ] == [crosswalk]
        assert route.called

    @respx.mock
    def test_translate_marking(self):
        route = respx.post(_ctx_url("crosswalk/translate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_translation()),
                headers=_HDR,
            )
        )
        result = _connect().crosswalk.translate(
            "state-to-district", marking="LEVEL-HIGH"
        )
        assert isinstance(result, ContextCrosswalkTranslationResult)
        assert result.result.status == "complete"
        assert json.loads(route.calls.last.request.content) == {
            "crosswalkId": "state-to-district",
            "marking": "LEVEL-HIGH",
        }

    @respx.mock
    def test_translate_assertions(self):
        route = respx.post(_ctx_url("crosswalk/translate")).mock(
            return_value=httpx.Response(
                200,
                json=_envelope(_translation()),
                headers=_HDR,
            )
        )
        result = _connect().crosswalk.translate(
            "state-to-district",
            assertions=[Assertion(categoryId="level", conceptId="high")],
        )
        assert result.result.status == "complete"
        assert "assertions" in json.loads(route.calls.last.request.content)

    @respx.mock
    def test_translate_requires_exactly_one_source(self):
        ctx = _connect()
        # Input validation happens before transport, so no request is needed.
        with pytest.raises(ValueError, match="exactly one"):
            ctx.crosswalk.translate("x")


def _audit_validation(
    rendered: str, *, inputWasValid: bool = True, role: str = "whole"
) -> dict:
    """How an audit judged one marking: facts, recognition and both verdicts."""
    return {
        "assertions": [
            {
                "categoryId": "level",
                "conceptId": rendered.split("/")[0],
                "confidence": "certain",
                "source": "parse",
            }
        ],
        "recognition": {
            "status": "complete",
            "role": role,
            "scope": "marking",
            "unmatched": [],
        },
        "valid": True,
        "inputWasValid": inputWasValid,
        "errors": [],
        "proposedFixes": [],
        "appliedFixes": [],
        "rendered": rendered,
    }


class TestDocument:
    @respx.mock
    def test_audit(self):
        route = respx.post(_ctx_url("document/audit")).mock(
            return_value=httpx.Response(
                200,
                json={
                    "resolution": {
                        "contextId": _CTX,
                        "resolvedVersion": "9.9.9",
                        "artifacts": [],
                        "sources": [],
                    },
                    "operationLimitations": [],
                    "responseProjection": {
                        "profile": "full",
                        "detailsComplete": True,
                        "omittedFields": [],
                        "counts": {
                            "nominations": 0,
                            "evidenceSpans": 0,
                            "guideUnits": 0,
                            "accessRuleResults": 0,
                            "contentRequirements": 0,
                            "contextRequirements": 0,
                        },
                    },
                    "result": {
                        "whole": "HIGH/I",
                        "wholes": [
                            {
                                "marking": "HIGH/I",
                                "start": 0,
                                "end": 6,
                            }
                        ],
                        "wholeValidation": _audit_validation("HIGH/I"),
                        "parts": [
                            {
                                "marking": "MED",
                                "text": "para",
                                "start": 10,
                                "end": 14,
                                "unitId": "part:1",
                                "validation": _audit_validation(
                                    "MED", inputWasValid=False, role="part"
                                ),
                            }
                        ],
                        "wholeCoversParts": {
                            "covered": True,
                            "missing": [],
                            "missingLabels": [],
                            "excess": [],
                            "excessLabels": [],
                            "rendered": "HIGH/I",
                        },
                        "unmarkedSpans": [
                            {
                                "unitId": "unmarked-1",
                                "start": 20,
                                "end": 25,
                                "text": "extra",
                            }
                        ],
                        "proceduralFlags": ["unmarked-content"],
                        "overallVerdict": "mixed",
                        "vocabulary": None,
                        "documentDigest": "sha256:test",
                        "guideAssessment": None,
                        "markingRequirements": {"whole": False, "part": False},
                        "limitations": [],
                    },
                },
                headers=_HDR,
            )
        )
        result = _connect().document.audit("a doc")
        assert isinstance(result, ContextDocumentAuditResult)
        report = result.result
        assert report.whole == "HIGH/I" and len(report.wholes) == 1
        assert len(report.parts) == 1 and report.parts[0].unit_id == "part:1"
        # Each audited marking carries its facts and how it was read, so a
        # caller rolls up or checks access without reading it a second time.
        part = report.parts[0].validation
        assert part.valid is True and part.input_was_valid is False
        assert part.assertions[0].concept_id == "MED"
        assert part.recognition.role == "part"
        assert report.whole_validation is not None
        assert report.whole_validation.input_was_valid is True
        assert report.whole_covers_parts is not None
        assert len(report.unmarked_spans) == 1 and report.overall_verdict == "mixed"
        assert json.loads(route.calls.last.request.content)["text"] == "a doc"


class TestErrors:
    @respx.mock
    def test_decision_error_preserves_public_code_detail_and_message(self):
        _describe_route()
        respx.post(_ctx_url("document/decision")).mock(
            return_value=httpx.Response(
                400,
                json={
                    "message": "The finding is not in the submitted document.",
                    "code": "INVALID_INPUT",
                    "detail": {"reason": "unknown-finding"},
                },
            )
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(EzClassifyClientError) as exc_info:
            ctx.document.decide(
                "HIGH",
                actor={"id": "a", "name": "A"},
                determination={"findingId": "finding:9", "decision": "accepted"},
            )
        assert exc_info.value.code == "INVALID_INPUT"
        assert exc_info.value.detail.reason == "unknown-finding"
        assert "The finding is not in the submitted document" in str(exc_info.value)

    @respx.mock
    def test_op_propagates_server_error(self):
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(404, text="context not found")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(
            EzClassifyClientError, match="REST API error 404"
        ) as exc_info:
            ctx.scheme.process("H")
        assert exc_info.value.status_code == 404

    @respx.mock
    def test_op_5xx_raises(self):
        # Complement to test_op_propagates_server_error; confirms 5xx is also surfaced.
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(500, text="internal server error")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(
            EzClassifyClientError, match="REST API error 500"
        ) as exc_info:
            ctx.scheme.process("H")
        assert exc_info.value.status_code == 500

    @respx.mock
    def test_connect_server_error_raises(self):
        # connect_context runs a describe probe; if that fails, it should raise.
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(404, text="context not found")
        )
        with pytest.raises(
            EzClassifyClientError, match="REST API error 404"
        ) as exc_info:
            connect_context(_BASE, context_id=_CTX, context_version=_VER)
        assert exc_info.value.status_code == 404

    @respx.mock
    def test_connect_failure_closes_transport(self):
        # When the resolve probe raises, the handle is unreachable, so the httpx
        # client opened by connect_context must be closed before re-raising.
        respx.get(f"{_BASE}/v1/ctx/{_CTX}/{_VER}").mock(
            return_value=httpx.Response(404, text="context not found")
        )
        created: list[httpx.Client] = []
        original_init = httpx.Client.__init__

        def tracking_init(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            created.append(self)

        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(httpx.Client, "__init__", tracking_init)
            with pytest.raises(EzClassifyClientError):
                connect_context(_BASE, context_id=_CTX, context_version=_VER)
        assert len(created) == 1
        assert created[0].is_closed

    @respx.mock
    def test_op_malformed_body_raises(self):
        # A 200 carrying something other than JSON is a malformed response, and
        # it surfaces as the documented client error rather than a decoder error.
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(200, content=b"not-valid-json", headers=_HDR)
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(MalformedResponseError, match="non-JSON body") as exc_info:
            ctx.scheme.process("H")
        assert exc_info.value.status_code == 200
        assert exc_info.value.path == "$"
        assert "scheme/process" in str(exc_info.value)

    @respx.mock
    def test_op_non_object_body_raises(self):
        # A JSON array where the operation contract promises an object is
        # reported against the operation, not as a model validation error.
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(200, json=[], headers=_HDR)
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(
            MalformedResponseError, match="expected a JSON object"
        ) as exc_info:
            ctx.scheme.process("H")
        assert "scheme/process" in str(exc_info.value)

    def test_blank_context_id_rejected(self):
        with pytest.raises(ValueError, match="context_id must not be blank"):
            connect_context(_BASE, context_id="  ", context_version=_VER)

    def test_blank_context_version_rejected(self):
        with pytest.raises(
            ValueError, match="context_version must not be only whitespace"
        ):
            connect_context(_BASE, context_id=_CTX, context_version="  ")

    @respx.mock
    def test_op_connection_error_raises(self):
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            side_effect=httpx.ConnectError("connection refused")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(EzClassifyClientError, match="Connection error") as exc_info:
            ctx.scheme.process("H")
        assert exc_info.value.status_code == 0

    @respx.mock
    def test_get_op_http_error_raises(self):
        # describe_concept uses _get; verify that path surfaces errors the same way.
        _describe_route()
        respx.get(_ctx_url("scheme/describe-concept")).mock(
            return_value=httpx.Response(404, text="concept not found")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(
            EzClassifyClientError, match="REST API error 404"
        ) as exc_info:
            ctx.scheme.describe_concept("UNKNOWN", "level")
        assert exc_info.value.status_code == 404

    @respx.mock
    def test_get_op_connection_error_raises(self):
        # _get path must surface RequestError as EzClassifyClientError with status_code=0.
        _describe_route()
        respx.get(_ctx_url("scheme/describe-concept")).mock(
            side_effect=httpx.ConnectError("connection refused")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(EzClassifyClientError, match="Connection error") as exc_info:
            ctx.scheme.describe_concept("L_H", "level")
        assert exc_info.value.status_code == 0

    @respx.mock
    def test_ctx_non_2xx_raises_typed_exception_not_runtime_error(self):
        # The context client raises EzClassifyClientError (typed), not
        # RuntimeError or a generic Exception, on any non-2xx response.
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(503, text="service unavailable")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(EzClassifyClientError) as exc_info:
            ctx.scheme.process("X")
        assert isinstance(exc_info.value, EzClassifyClientError)
        assert not isinstance(exc_info.value, RuntimeError)

    @respx.mock
    def test_ctx_404_status_code_distinguishable_from_connection_failure(self):
        # status_code is the discriminant: HTTP 404 → 404, connection failure → 0.
        # Callers branch on exc.status_code without catching a second exception type.
        _describe_route()
        respx.post(_ctx_url("scheme/process")).mock(
            return_value=httpx.Response(404, text="not found")
        )
        ctx = connect_context(_BASE, context_id=_CTX, context_version=_VER)
        with pytest.raises(EzClassifyClientError) as exc_info:
            ctx.scheme.process("X")
        assert exc_info.value.status_code == 404
        assert exc_info.value.status_code != 0
