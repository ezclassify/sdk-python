# Code generated from vendored contracts@ba53d97d76a76ade7395e99d5b24c999dc5869ecd0b81a329b94ffb628e513d2. DO NOT EDIT.
"""Pydantic models generated from EzClassify's vendored OpenAPI and JSON Schemas."""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Dict, List, Literal, Optional, Union

from pydantic import ConfigDict, Field, StrictBool

from ._model_helpers import (
    _ClosedOnConstruction,
    _ContextDescriptionMixin,
    _KnownOnConstruction,
    _WireModel,
)
class Confidence(str, Enum):
    """Confidence assigned to an assertion by the processing pipeline."""

    certain = 'certain'
    inferred = 'inferred'
    repaired = 'repaired'

class Warning(_WireModel):
    """A non-blocking informational signal surfaced in a result's `warnings`.

    Unlike `ValidationError`, warnings never affect `valid`. `kind: 'deprecation'` fires
    when a deprecated concept is asserted, and `replacement` names a suggested successor
    concept. `kind: 'rule'` fires when a scheme's authored `warn` rule matches the
    marking, with the rule's id as `ruleId`. A `notice` explains the operation itself
    and can carry a machine-readable code such as `whole-unverified`.

    A marking's warnings come in a fixed order: deprecations first, then the scheme's
    rule warnings in the order the scheme declares its rules, then the engine's notices.
    An aggregate's warnings are about the rolled-up marking, not about each marking that
    fed it.
    """

    category_id: Optional[str] = Field(default=None, alias='categoryId')
    """Category this warning relates to (when applicable)"""
    code: Optional[str] = None
    """Open engine code for a notice, when one is available."""
    concept_id: Optional[str] = Field(default=None, alias='conceptId')
    """Concept this warning relates to (when applicable). A rule warning names one when the
    rule's `when` names exactly one concept the marking holds.
    """
    concept_name: Optional[str] = Field(default=None, alias='conceptName')
    """Resolved operational display for `conceptId` (the concept's rendered marking view),
    for a consumer that shows the warning next to the concept. `conceptId` stays as the
    machine key; this is the human-visible string.
    """
    kind: Union[Literal['deprecation', 'rule', 'notice'], str]
    """Warning kind: 'deprecation' for a deprecated concept, 'rule' for a scheme's authored
    `warn` rule, 'notice' for the engine's own notice.
    """
    message: str
    """Human-readable message"""
    replacement: Optional[str] = None
    """When kind=deprecation, the suggested replacement concept id (if any)"""
    replacement_name: Optional[str] = Field(default=None, alias='replacementName')
    """When kind=deprecation, the resolved operational display for `replacement` (the
    successor concept's rendered marking view). `replacement` stays as the machine key;
    this is the human-visible string.
    """
    rule_id: Optional[str] = Field(default=None, alias='ruleId')
    """Authored rule id for a rule warning."""

class ValidateResult(_WireModel):
    """What validate answers about one marking: the facts it states once settled, whether
    they stand, and what a reader needs to show why not.

    Validate is the reader's call. A host that displays a marking, gates on it, stores
    it, or hands its facts to an access check or a rollup calls it. The result carries
    no fix paths, no corrections to the text and no output beyond the one rendering,
    because a reader is not writing the marking. The author's call is process, and a
    `ProcessResult` is this result with the authoring answers added.

    Each field means the same wherever it appears: on a validate or process result, on
    each region of a scan, in-process or over a wire.

    Scheme and engine metadata (schemeVersion, schemeId) are not on the result; read
    them from `engine.version`, `engine.scheme.id` and `engine.scheme.version` instead.
    """

    applied_fixes: List[Change] = Field(alias='appliedFixes')
    """Every change the engine actually made while settling the marking: a departure from
    canonical spelling or order that recognition read through, a repair, a fact a rule
    required, a handed-in fact settling removed, or text read in the other role from the
    one the request names. A removed fact is named with the reason it was removed,
    including a fact handed in with a derived source label that the run does not derive
    again. A requirement that conflicts with an existing concept is not added and
    appears in errors and proposed fixes, with no applied change. Repair never removes
    an author-stated concept. These are the reasons a marking can be `valid` while
    `inputWasValid` is false.

    A departure from spelling or order is reported here without a position. On a process
    result, `recognition.corrections` reports the same departure with the span of the
    text it covers. They are one change seen two ways, so a display shows one of them,
    not both. The role departure, `recognition-role`, is about the whole text: it has no
    span and no entry in `recognition.corrections`, so it is reported only here, and a
    display that shows corrections in place of this list still shows it.
    """
    assertions: List[Assertion]
    """The facts the marking states, as the engine settled them.

    Listed in print order: the order the rendered marking places each concept; a concept
    the rendering leaves out appears where it would print. A concept the rendering has
    no place for at all follows the others of its category, or comes last when its
    category has none, in the order the scheme declares.
    """
    assessment: RenderAssessment
    """The assessment of `rendered`: what it wrote of these facts, what it left out, what
    collapsed into an equivalent, and what it could not write at all. When `rendered`
    carries more than one surface, this is the combined assessment `RenderResult`
    describes. Read it before treating `rendered` as a transport.
    """
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Portable scheme-derived display color for the settled marking. Embedding hosts may
    override this presentation default.
    """
    errors: List[ValidationError]
    """What the scheme's rules find wrong with the settled marking. Any entry makes `valid`
    false.
    """
    explanations: Optional[List[AggregateExplanation]] = None
    """How `document.parts` combined for comparison with the whole. Omitted when the engine
    made no rollup decisions for those parts.
    """
    input_was_valid: StrictBool = Field(alias='inputWasValid')
    """True when the text or facts as given needed no change to stand.

    Defined here once, and judged after the same settling as `valid`. A marking can be
    `valid` without having been valid as given: the engine settled it into one that
    stands. A result whose `inputWasValid` is false always says why: each change the
    engine made is in `appliedFixes`, and whatever it could not settle is in `errors`.

    Right as written is judged against the view the text was read as, the one
    `recognition.inputFormat` reports, or for text read on more than one surface, the
    view each surface's part was read as. A fact settling adds, including a restored
    tier parent, counts against it only when that view writes the fact. A view that
    leaves the fact out writes the same text with the fact as without it, so the text
    was right already. Text read as no single view counts the fact when any view that
    read it writes it. Facts handed in with no text are judged against what a request
    that names no output writes them in, by the rule `rendered` follows.

    Text is also not right as written when the request names a role and recognition
    decided the text is a view of the other role, as `recognition.role` reports. The
    result carries that departure in `appliedFixes` under `recognition-role`, and
    `valid` is judged as it would be without it. A request that names its input format
    has said which view the text is: the text is judged as that view, and no role
    departure is raised. On a scan region and on a marking a document audit judges, the
    role the marking's place gives it stands for the request's role: a region found
    inside a wrapper is a part, and an audit judges each marking in the role it has in
    the document.
    """
    notices: List[Notice]
    """The notices the scheme attaches to the concepts in `assertions`, collected the same
    way `SchemeEngine.collectNotices()` collects them. Always present, empty when the
    marking carries none, so a consumer can read the field without checking that it
    exists.
    """
    recognition: Optional[RecognitionResult] = None
    """What recognition made of the text: how far it got, what it read the text as, and
    what it could not account for.

    Present exactly when there was text to recognize. Given facts, nothing was read, and
    the field is absent rather than carrying a made-up status about an input that does
    not exist. The same holds for every other result built from carried facts, notably a
    crosswalk's target.
    """
    rendered: str
    """The settled marking, in one string.

    It is written in the output the request names, and in that output alone. With none
    named, a scheme without `render.surfaces` writes its default format, and a scheme
    with them writes each surface the result writes in its default for the marking's
    role, by the rule `RenderConfigDoc.surfaces` states. Every operation that returns
    this shape follows that one rule.

    For a scheme that declares `render.surfaces`, the string holds the outputs
    `RenderConfigDoc.surfaces` selects, in declared surface order and joined by
    `render.surface_separator`: the one output a request names, or with none named the
    one default that writes every other surface's scope beside its own, else each
    surface's default. An output that writes nothing adds nothing, and outputs written
    as XML attributes in one namespace merge into one attribute list. One refused output
    refuses the whole string, and `assessment` says which one and why.
    """
    valid: StrictBool
    """True when the marking stands once the engine has settled it: read, repaired,
    completed by what the scheme's rules imply, and judged with no error left.

    Defined here once, and every result that reports `valid` means this, whichever
    operation produced it and whichever door it came through. Reading is tolerant on
    purpose, so the engine settles what it can. Whether the text was right as written is
    what `inputWasValid` and `appliedFixes` answer; no request asks the engine to settle
    less, so validate and process give the same `valid` for the same input, role, scope
    and document.
    """
    warnings: List[Warning]
    """Advisories that do not affect `valid`, such as a deprecated concept."""

class AccessDecision(_WireModel):
    """Overall access decision with per-rule breakdown.

    Returned by `AccessEngineAdapter.check()`. `granted` is `true` only when every
    applicable rule granted access. Inspect `rules` to surface per-category denial
    reasons in an authorization UI: every denial carries a human-readable `reason`. A
    check that reaches its work ceiling is refused rather than answered, so `granted:
    false` always means a rule denied.
    """

    granted: StrictBool
    """True when all applicable rules granted access."""
    rules: List[AccessRuleResult]
    """One result per rule in the policy, in policy order."""
    warnings: List[Warning]
    """Warnings from preparing and evaluating the target, including automatic changes.
    Present on granted and denied decisions; empty when none apply.
    """

class AccessRequirementsDescription(_WireModel):
    """Aggregated immutable-policy requirements for a trusted target."""

    marking: Optional[str] = None
    """Normalized marking when the caller supplied or derived one."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved display color of the marking, when the scheme supplies one."""
    assertions: List[DisplayedAssertion]
    """Settled assertions in print order, each with its display text."""
    access: ArtifactReference
    """Access artifact whose policy was described."""
    scheme: ArtifactReference
    """Scheme artifact used to normalize the target."""
    applied_rules: List[RuleReference] = Field(alias='appliedRules')
    """Qualified rules activated by the trusted target."""
    rules: List[AccessRuleDescription]
    """Per-rule immutable-policy descriptions."""
    combined_attributes_needed: List[str] = Field(alias='combinedAttributesNeeded')
    """Union of subject and environment paths needed to evaluate the target."""

class AccessRuleDescription(_WireModel):
    """Public information about an access rule. Show the name and any explanation the
    policy author supplied. Use `attributesNeeded` to collect inputs for an access
    check.
    """

    rule: RuleReference
    """Qualified rule being described."""
    access: ArtifactReference
    """Access artifact that owns the rule."""
    scheme: ArtifactReference
    """Scheme artifact whose assertions the rule evaluates."""
    name: str
    """Human-readable rule name."""
    description: Optional[str] = None
    """Public explanation supplied by the policy author."""
    attributes_needed: List[str] = Field(alias='attributesNeeded')
    """Subject or environment paths required to evaluate the rule."""
    depends_on: List[RuleReference] = Field(alias='dependsOn')
    """Qualified rules this rule depends on."""
    overrides: List[RuleReference]
    """Qualified rules this rule overrides."""

class AccessRuleResult(_WireModel):
    """What a single qualified access rule decided about the marking."""

    modernized_from: Optional[List[ConceptModernization]] = Field(default=None, alias='modernizedFrom')
    """Deprecated-to-current concept substitutions that processing applied to the data
    before this rule was evaluated.

    Present only when the data carried a deprecated concept. It completes the
    explanation of the decision: the marking the document bears, the current concept it
    resolved to, and the outcome for that concept. A consumer showing why access was
    granted or denied should surface it, so the verdict is never reported against a
    concept the reader never saw.
    """
    name: str
    """Name to show in a decision explanation."""
    outcome: Union[Literal['granted', 'not-applicable', 'denied'], str]
    """Granted or denied when the rule applied, not-applicable when it did not match the
    marking.
    """
    reason: Optional[str] = None
    """Why the rule reached its decision. Required for a denial."""
    rule: RuleReference
    """Qualified rule identity and semantic digest."""

class AccessRules(_WireModel):
    """Response body for GET /v1/ctx/{ctxId}/{version?}/access/rules: every rule in the
    context's access policy, with the policy's own marking.
    """

    marking: Optional[str] = None
    """The access policy document's own overall marking, exactly as its `access.marking`
    writes it. Display only: never interpreted. Omitted when the document declares none.
    """
    rules: List[AccessRuleDescription]
    """Descriptions for every rule in the access policy, in declared order."""

class AggregateExplanation(_WireModel):
    """Why the combined marking holds what it does in one category."""

    category_id: str = Field(alias='categoryId')
    """Category the explanation concerns."""
    reason: str
    """Why these markings produced this outcome."""
    concepts: Optional[List[str]] = None
    """Concept ids in the final result for `categoryId`, when applicable."""
    left_out: Optional[List[str]] = Field(default=None, alias='leftOut')
    """Ids of concepts some part holds that a rollup step left out of the result: in a
    category the step decided, in a `list` that went with the concept heading it, or in
    any category when the step removes the concept. Also the members a group consumes,
    which stay in `assertions` and are not written. `reason` names the same concepts in
    words. Absent when nothing was left out.
    """

class AggregateResult(_WireModel):
    """The combined whole produced by rolling up several markings. The engine applies
    changes during the rollup and reports the verdict on that whole. Every shared field
    has the meaning in `ValidateResult`.
    """

    applied_fixes: List[Change] = Field(alias='appliedFixes')
    """The changes the rollup made to reach the combined marking."""
    assertions: List[Assertion]
    """The assertions of the combined marking, listed in print order as a validate result's
    are: the order the rendered marking places each concept; a concept the rendering
    leaves out appears where it would print.
    """
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Portable scheme-derived display color for the final post-rollup marking. Embedding
    hosts may override this presentation default.
    """
    errors: List[ValidationError]
    """The constraints the combined marking violates."""
    explanations: Optional[List[AggregateExplanation]] = None
    """Explanations of the combined marking by category."""
    notices: List[Notice]
    """The notices the scheme attaches to the concepts in `assertions`, collected the same
    way `SchemeEngine.collectNotices()` collects them. Always present, empty when the
    aggregate carries none, so a consumer can read the field without checking that it
    exists.
    """
    rendered: str
    """The combined marking, written in the output format. When `valid` is false it shows
    only what could be combined, and is not a marking to use. The `refused` mark is on
    `assertions`. This text cannot carry it.
    """
    valid: StrictBool
    """True when the combined marking stands once settled, as `ValidateResult.valid`
    defines it.
    """
    warnings: List[Warning]
    """Advisory signals about the combined marking."""

class ArtifactReference(_WireModel):
    """Identifies an immutable artifact participating in a composed operation."""

    kind: Annotated[Union[Literal['scheme', 'layer', 'guide', 'access', 'crosswalk', 'context'], str], _KnownOnConstruction]
    """Artifact family."""
    id: str
    """Artifact identifier."""
    version: str
    """Resolved immutable artifact version."""
    digest: Optional[str] = None
    """Content digest when the resolver can supply one."""

class Assertion(_ClosedOnConstruction):
    """A concept asserted in a category during processing, with how it was produced and
    where it came from.

    Assertions are the core data unit flowing through the engine pipeline. `confidence`
    records how the assertion was produced: `'certain'` when read or handed in as
    stated, `'inferred'` when an inference rule added it, and `'repaired'` when the
    engine added or rewrote it while repairing the marking. `source` says where the
    assertion came from.
    """

    category_id: str = Field(alias='categoryId')
    """The id of the category the concept is asserted in."""
    concept_id: str = Field(alias='conceptId')
    """The id of the concept."""
    confidence: Annotated[Union[Confidence, str], _KnownOnConstruction] = Confidence.certain
    """How the assertion was produced: `certain` when read or handed in as stated,
    `inferred` when an inference rule added it, or `repaired` when the engine added or
    rewrote it while repairing the marking.
    """
    refused: Optional[StrictBool] = None
    """True when this fact comes from a marking that was refused: one that was not valid or
    was not read completely. Every fact of such a result has it, and no fact of a
    marking that stands does.

    An answer made from facts that have it does not stand either:

    - A result that says whether it stands says it does not, and its facts have the mark
      too: a rollup of assertion sets and a translation. The error is
      `refused-assertion`.
    - An operation whose answer cannot say so throws `INVALID_INPUT`: an access check,
      access requirements, rendering and collecting notices.

    A whole whose facts have the mark is no whole to compare with. A part or a rollup
    read against it keeps its own verdict, and the `whole-unverified` warning says it
    was not checked against its whole.

    Processing, validating, explaining and suggesting judge the facts as a marking of
    their own and ignore the mark, so an editor can show, correct and submit what was
    read.
    """
    replaced_concept_id: Optional[str] = Field(default=None, alias='replacedConceptId')
    """The deprecated concept this assertion was modernized from.

    Set when processing rewrote a deprecated concept into the replacement its scheme
    declares. `conceptId` is the current concept every downstream stage evaluates; this
    field records what the data was actually marked with, so an explanation can show the
    substitution ("concept A was replaced by concept B; B is what your access was
    compared against") instead of silently presenting a concept the document never
    carried.

    It travels on the assertion rather than alongside it because assertion arrays are
    the engine's state transport: an access check made from transported assertions can
    still explain the substitution.
    """
    source: str = "parse"
    """Where this assertion came from. An open string: the engine labels the facts it adds,
    and a caller or a host may label the facts it hands in however it likes.

    Four labels mean the engine derived the fact, so it derives the fact again each time
    it settles a marking. These are `infer`, `repair` with either `sourceRule` or
    `sourceCode`, `default` for a category default, and `whole` for a value a part took
    from its whole. When validate, process or explain settles a marking, a fact handed
    in under one of them is set aside and comes back only if the engine derives it
    again, so no label can make a removal silent.

    `replacement` marks a value a rule wrote in place of one the author wrote, with the
    rule in `sourceRule`. Unlike `infer`, the engine cannot derive it again, because the
    value that triggered the rule is gone. It is kept as given when a result's facts are
    handed back.

    Every other label is the author's statement and is kept as given: `parse` (read from
    text), `user` (handed in by a caller), `aggregate` (a value a rollup states as its
    own, even one a contributor derived or took from its whole), every other label the
    engine writes on a result, and any label a caller or host chooses, such as `stated`.
    """
    source_code: Optional[str] = Field(default=None, alias='sourceCode')
    """Engine cause of a derived fact when no authored rule produced it. Examples include
    `tier-child-requires-parent` and `header-of-stated-member`. The set is open. An
    assertion cannot have both `sourceCode` and `sourceRule`.
    """
    source_rule: Optional[str] = Field(default=None, alias='sourceRule')
    """The authored rule that produced this assertion, when one did."""
    value: Optional[str] = None
    """The value of a concept that takes one (`text_input`).

    A value handed in is read the way a value in text is: it settles in the spelling the
    concept's encoding stores. One the encoding cannot read is reported as the error
    `invalid-assertion-value`, and a concept that takes a value, handed in with none, as
    `missing-assertion-value`. See `ValidationError`.
    """

class AssertionReference(_WireModel):
    """Compact reference to an assertion without engine-production metadata."""

    category_id: str = Field(alias='categoryId')
    """Category containing the asserted concept."""
    concept_id: str = Field(alias='conceptId')
    """Asserted concept identifier."""
    value: Optional[str] = None
    """Captured value for value-bearing concepts."""

class AssertionSupport(_WireModel):
    """De-duplicated content lineage for one compiled assertion."""

    support_id: str = Field(alias='supportId')
    """Content-derived stable support identifier."""
    assertion: AssertionReference
    """Assertion supported by the cited facts and rules."""
    rules: List[RuleReference]
    """Direct and computed rules contributing to the assertion."""
    evidence: List[ContentEvidenceSpan]
    """Canonically ordered evidence for the assertion."""
    fact_references: List[GuideFactReference] = Field(alias='factReferences')
    """Human-decision or projected facts supplying the assertion."""

class AssessmentLimitation(_WireModel):
    """Explains why an assessment dimension or conclusion is constrained."""

    code: str
    """Stable machine-readable limitation code."""
    scope: Optional[str] = None
    """Optional operation scope affected by the limitation."""
    reason: str
    """Human-readable explanation safe for the selected response profile."""

class CalendarDateValueEncoding(_WireModel):
    """A value that is a calendar date: a real year, month and day."""

    type: Literal['calendar-date']
    """A calendar date: a real year, month and day. Never a timestamp."""
    canonical: Literal['YYYY-MM-DD']
    """The spelling the value is stored in."""
    accepts: List[Union[Literal['YYYYMMDD', 'YYYY-MM-DD'], str]]
    """Spellings accepted on input."""
    views: Optional[Dict[str, Union[Literal['YYYYMMDD', 'YYYY-MM-DD'], str]]] = None
    """Per-view output spelling; views not named here use `canonical`."""

class CategoryView(_WireModel):
    """Resolved view of a scheme category, suitable for display and selection UIs.

    Returned by `SchemeEngineAdapter.listCategories()` with resolved labels and
    requirements.
    """

    id: str
    """Unique category identifier."""
    label: str
    """Resolved human-readable label (always a plain string)."""
    required: StrictBool
    """True when an unconditional marking requirement names this category in `all_of`.
    Membership in `any_of` alone does not require it.
    """
    single: Optional[StrictBool] = None
    """Whether only one concept can be selected in this category."""
    sort: Optional[List[Union[Literal['position', 'alphabetical'], str]]] = None
    """Sort keys for this category, in priority order."""
    position_overrides: Optional[Dict[str, float]] = Field(default=None, alias='positionOverrides')
    """Concept positions used only by this category's position sort."""
    scopes: Optional[List[str]] = None
    """Scope IDs this category is visible in."""
    position: Optional[float] = None
    """Declared rendering position (lower = earlier). Not resolved from array order."""
    hierarchy_root: Optional[StrictBool] = Field(default=None, alias='hierarchyRoot')
    """When true, the category grades its concepts by severity `rank`, and a coverage
    comparison counts a whole-marking concept here as covering a part's concept of equal
    or lower rank. It does not change rendering.
    """
    default_concept: Optional[str] = Field(default=None, alias='defaultConcept')
    """Concept ID to assert automatically when no selection exists in this category. With
    `single: true`, this provides a default level. Present only when the scheme's
    `default_concept` for the category always applies. A default that depends on a
    condition is applied by the engine and not described here.
    """

class Change(_WireModel):
    """A change the engine actually made while processing. Lives in `appliedFixes`; a
    declined addition is not a change.
    """

    action: Union[Literal['add', 'remove', 'replace', 'reorder'], str]
    """'add' (only `adds` set), 'remove' (only `removes` set), 'replace' (both), 'reorder'
    (neither: the input parsed via a tolerant rule; the canonical form is in the
    result's `rendered`).
    """
    adds: Optional[List[AssertionReference]] = None
    """Concepts the change added. Set for `add` and `replace`."""
    kind: str
    """Cause of the change. `rule` identifies an authored rule. Other causes include
    `deprecation`, `recognition-role`, `recognition-case`, `recognition-alias`,
    `recognition-order` and `recognition-separator`. Display `message` for an unfamiliar
    kind.
    """
    message: str
    """What the change did, in words."""
    removes: Optional[List[AssertionReference]] = None
    """Concepts the change removed. Set for `remove` and `replace`."""
    rule_id: Optional[str] = Field(default=None, alias='ruleId')
    """The authored rule id. Present exactly when `kind` is `rule`."""
    trigger_concept_ids: Optional[List[str]] = Field(default=None, alias='triggerConceptIds')
    """Concepts that prompted this change, independent of category and value."""

class CheckCoverageResult(_WireModel):
    """Result of a coverage check. The engine is given a list of part markings and a single
    whole marking, aggregates the parts in the scheme's format, then compares the whole
    with the parts category by category.

    A whole can fail to cover its parts in two ways, and each has its own field.
    `missing` is what the parts need that the whole does not carry. `excess` is what the
    whole carries that the parts do not account for. A caller tells "add this" from
    "remove this" by which field a concept is in, not by reading error text.

    How a category is judged comes from how the scheme rolls it up. A category that a
    rollup pipeline names is judged as a `pipeline` category, whatever rollup it
    declares. Every other category is judged by the rollup it declares.

    In a `union` category the whole must carry every value the parts roll up to, and
    anything it lacks is missing. A value no part carries is allowed on the whole and is
    not excess.

    In an `intersection` category the whole may carry only values every part allows, and
    anything else it carries is excess. A shorter list, or none, is allowed and is not
    missing.

    In a `max` or `min` category the parts roll up to one value, ordered by rank. The
    whole must sit at or above that value for `max`, and at or below it for `min`. A
    whole anywhere else is reported once, under `missing`, and never under `excess`. The
    value reported is the parts' own value.

    In a `pipeline` category the whole covers when rolling it up with the parts leaves
    it unchanged. This relies on the pipeline leaving a whole rolled up on its own
    unchanged, which the scheme author has to make true.

    The findings in `pipeline` categories are worked out for all the categories one
    pipeline names together. First they are narrowed to what the parts roll up to on
    their own: a value the rollup of whole and parts adds is missing only when the
    parts' own rollup carries it, and a whole value that rollup drops is excess only
    when the parts' own rollup does not carry it. The narrowed findings are then tested
    by acting on every finding of the report: the excess is taken out of the whole and
    the missing is put in, replacing what a single-value category held. They are
    reported only when that gives a whole that is valid under the scheme's rules and
    covers the parts in every category, judged against the parts' rollup. Otherwise, and
    whenever narrowing would leave nothing, the findings are not narrowed: every value
    the rollup of whole and parts adds is missing, and every whole value it drops is
    excess, including one the parts carry. Pipelines are decided one at a time, in the
    order the scheme lists them. Each is judged with the findings already decided for
    the pipelines before it and the full findings for those after it.

    In a `first` category the parts roll up to one value and the rollup has no
    restrictive direction, so the whole must state that value. A whole that states a
    different one is reported once, under `missing`, as the value it should state, and
    never under `excess`. In such a category that holds several values, values the whole
    states beyond the picked one are not reported.

    In a category where the scheme has an `expand_group` rule, a whole that carries
    every member a group declares in that category states the group, and the group is
    not missing from it. This does not apply to a category whose rollup has no
    restrictive direction (`first`), where the whole must state what the parts roll up
    to as it is.

    In a `union` or `pipeline` category the scheme marks as a hierarchy root, a whole
    value ranked at or above a needed value also covers it.

    With no non-empty parts, a valid whole is covered and both lists are empty.

    The parts are rolled up by the same steps `aggregate` runs. Coverage compares a
    whole with that rollup; it does not check the scheme's steps themselves.

    `rendered` is the aggregate of the parts rendered in the requested format; the UI
    can display it directly as the computed rollup without a separate aggregate()
    round-trip.
    """

    explanations: Optional[List[AggregateExplanation]] = None
    """Explanations of the rollup in `rendered` by category."""
    covered: StrictBool
    """Whether the whole covers the parts. True when `missing` and `excess` are both empty
    and no rollup was refused. False otherwise; `missing`, `excess` and `refusals`
    together say why.
    """
    missing: List[Assertion]
    """Concepts the parts need that the whole does not carry, judged per category as
    described on this type. In a `pipeline` category whose findings are not narrowed,
    this can include a value the pipeline itself adds when it rolls the whole up with
    the parts. Empty when the whole lacks nothing. They are marked `refused` when the
    marking the parts come to does not stand.
    """
    missing_labels: List[str] = Field(alias='missingLabels')
    """Display labels for the concepts in `missing`, for showing to a person. A label
    appears once even when several concepts display the same way, so the list can be
    shorter than `missing` and is not aligned with it by position. Where the operation
    takes an output format, labels are spelled in it. Empty when `missing` is empty.
    """
    excess: List[Assertion]
    """Concepts the whole carries that the parts do not account for, judged per category as
    described on this type. In a `pipeline` category whose findings are not narrowed it
    means every whole value the rollup of whole and parts drops, which can include
    values the parts carry. Everywhere else it means values the parts do not allow.

    Concepts appear as the author wrote them. When a written value brought others with
    it, such as a group that stands for its members, only the written value is listed,
    not the members. In a category where nothing in excess was written by the author,
    every excess value is listed. `excess` is empty only when the whole carries nothing
    the parts do not account for.
    """
    excess_labels: List[str] = Field(alias='excessLabels')
    """Display labels for the concepts in `excess`, for showing to a person. A label
    appears once even when several concepts display the same way, so the list can be
    shorter than `excess` and is not aligned with it by position. Where the operation
    takes an output format, labels are spelled in it. Empty when `excess` is empty.
    """
    rendered: str
    """The parts' aggregate, written in the requested format, so a UI can show the computed
    rollup without a separate aggregate call. Empty when there are no part markings.
    """
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color of the computed rollup, when available."""
    refusals: Optional[List[ValidationError]] = None
    """What the scheme said when it refused a rollup this check computed, in the scheme's
    own words: the parts rolled up together, or the whole rolled up with them.

    Markings that are each valid can still combine into a state the scheme does not
    allow, and that is a defect in the document rather than in the request: it is the
    answer a coverage check exists to give, so it is reported here instead of raised.
    Absent when no rollup was refused. Missing and excess concepts are never reported
    here; they have their own fields.

    Each entry names the constraint and carries the message the rule wrote, which is
    where the contributing markings are named.
    """

class CompositeEncodingField(_WireModel):
    """One component of a resolved `composite` encoding."""

    name: str
    """Component name, used in diagnostics."""
    type: Union[Literal['text', 'concept'], str]
    """Whether the component is free text or a reference to known concepts."""
    required: Optional[StrictBool] = None
    """Whether the component must be present. Default true."""
    prefix: Optional[str] = None
    """Written once before the component."""
    suffix: Optional[str] = None
    """Written once after the component."""
    concepts: Optional[List[str]] = None
    """`type: concept`: the concept ids this component may name."""
    view: Optional[str] = None
    """`type: concept`: the view the component is written in."""

class CompositeValueEncoding(_WireModel):
    """An ordered set of components stored as one normalized string."""

    type: Literal['composite']
    """An ordered set of components stored as one normalized string."""
    separator: Optional[str] = None
    """Joins the components."""
    fields: List[CompositeEncodingField]
    """The components, in the order they are written."""

class ConceptColor(_WireModel):
    """Portable scheme-default display colors, carried as a text/background pair so
    contrast is authored together. In category mode they are declared only on concepts
    in the category named by `render.color_from`; consuming hosts may override them.

    Both values are CSS hex (`#rgb` or `#rrggbb`). The pair travels together so a host
    never composes one authored color against an unknown surface (the white-on-white
    failure mode).
    """

    background: str
    """Background color as a CSS hex string."""
    text: str
    """Text/foreground color as a CSS hex string."""

class ConceptDescription(_WireModel):
    """Pre-formatted tooltip content for a concept: name, definition, guidance, and
    applicable rules.
    """

    concept_id: str = Field(alias='conceptId')
    """The id of the concept described."""
    category_id: str = Field(alias='categoryId')
    """The category the concept belongs to."""
    name: str
    """The concept's display name."""
    marking: Optional[str] = None
    """Authored part marking for the concept entry, for reference display."""
    views_marking: Optional[str] = Field(default=None, alias='viewsMarking')
    """Part marking for view values. When absent, display the concept marking."""
    members_marking: Optional[str] = Field(default=None, alias='membersMarking')
    """Part marking for membership. When absent, display the concept marking."""
    definition: Optional[str] = None
    """What the concept means, as the scheme defines it."""
    guidance: Optional[str] = None
    """How to apply the concept, as the scheme advises."""
    rules: Optional[List[str]] = None
    """The scheme's rules that involve the concept, each as a sentence."""
    lines: List[str]
    """Pre-formatted lines for tooltip display (header, description, guidance, rules).
    """

class ConceptModernization(_WireModel):
    """One deprecated-to-current concept substitution that processing applied before an
    access rule was evaluated.

    The two display strings are the forms a reader sees in the marking.
    """

    concept_id: str = Field(alias='conceptId')
    """Current concept the access rule was evaluated against."""
    replaced_concept_id: str = Field(alias='replacedConceptId')
    """Deprecated concept the data was actually marked with."""
    concept_display: str = Field(alias='conceptDisplay')
    """Resolved operational display for `conceptId`."""
    replaced_concept_display: str = Field(alias='replacedConceptDisplay')
    """Resolved operational display for `replacedConceptId`."""

class ConceptNotice(_WireModel):
    """Regulatory or handling notice attached to a concept: the text the marking requires,
    what kind of notice it is, and whether showing it is mandatory. Whether a notice
    applies to a marking is the engine's to decide; a result carries the notices that
    apply as `Notice` entries.

    Where the text appears and how it is styled are the host's to decide. A scheme
    states what has to be said, not where the document says it.
    """

    type: Union[Literal['warning', 'admonition'], str]
    """What kind of notice this is."""
    required: StrictBool
    """Whether this notice MUST be displayed (regulatory requirement)"""
    text: str
    """The notice text the marking requires."""
    views: Optional[Dict[str, str]] = None
    """The value this notice is registered under, keyed by view.

    A view that has a controlled vocabulary for notices spells this notice as one of its
    values; a view that has none, or that does not register this particular notice, has
    no entry here and the notice travels unregistered. The value belongs to the notice
    because that is what it names: a second notice on the same concept is a second
    registration.
    """

class ConceptSuggestion(_WireModel):
    """A concept a picker may offer, with its selection state and display views."""

    kind: Literal['concept']
    """A concept in one category."""
    concept_id: str = Field(alias='conceptId')
    """The id of the suggested concept."""
    category_id: str = Field(alias='categoryId')
    """The category the concept belongs to."""
    label: str
    """Primary display label in the current render format."""
    description: str
    """Secondary label (longer name or alternate view)."""
    name: str
    """Human-readable concept name."""
    views: Dict[str, str]
    """All views for this concept."""
    group: str
    """Category label for UI grouping."""
    selected: StrictBool
    """True if this concept is already in the current marking."""
    order: int
    """Zero-based dense ordinal of the concept's resolved position. Concepts at the same
    authored position share an ordinal. Authored positions may be fractional. This value
    is always a whole number.
    """
    depth: Optional[int] = None
    """Zero-based indentation level in the returned browse order. Omitted when the result
    supplies no hierarchy for the suggestion.
    """
    source: Optional[Union[Literal['parse', 'alias'], str]] = None
    """How the concept matched the input, when reported."""
    gated: Optional[StrictBool] = None
    """True when this concept matches the active filter but cannot sit with what the
    marking holds: a forbidden combination or an exclusive choice. Gated suggestions are
    surfaced as non-selectable, explanatory rows so the user can see why the concept is
    unavailable. Only populated when the caller passes `includeGated: true` and a filter
    is active. An ordinary requirement gives a hint in `requires`. Choices withheld
    until the marking is established are absent.
    """
    requires: Optional[List[SuggestionRequirement]] = None
    """Concepts this choice would newly require. The option stays selectable. Once chosen,
    each unmet requirement is an ordinary validation error. Omitted when the choice
    creates no new requirements.
    """

class ConceptView(_WireModel):
    """Resolved view of a concept, suitable for display and adapter consumers.

    Returned by `SchemeEngineAdapter.getConceptsInCategory()`. Field names mirror the
    YAML `ConceptDoc` shape. `position` and `rank` are concrete numbers (already
    resolved from relative specs by the loader).

    `rulesReferencing` is populated by `buildSchemeView` (Handbook) and omitted by
    `getConceptsInCategory`; treat it as absent unless explicitly set.
    """

    id: str
    """Unique concept identifier."""
    name: str
    """Human-readable display name."""
    marking: Optional[str] = None
    """Authored part marking for the concept entry, for reference display."""
    views_marking: Optional[str] = Field(default=None, alias='viewsMarking')
    """Part marking for view values. When absent, display the concept marking."""
    members_marking: Optional[str] = Field(default=None, alias='membersMarking')
    """Part marking for membership. When absent, display the concept marking."""
    views: Dict[str, str]
    """Display representations keyed by view name; includes at least `'default'`."""
    color: Optional[ConceptColor] = None
    """Portable scheme-default display color pair, present only on concepts in the scheme's
    category-based `color_from` mode. Absent otherwise.
    """
    aliases: List[str]
    """Alternative strings that parse to this concept."""
    categories: List[str]
    """Category IDs this concept belongs to."""
    parents: List[str]
    """Broader concept IDs forming the hierarchy chain."""
    position: float
    """Resolved rendering position within a category (lower = earlier)."""
    rank: Optional[float] = None
    """Resolved severity rank for max/min rollup aggregation (higher = more severe)."""
    tier: Optional[str] = None
    """Tier label: marks this concept as a partial marking."""
    members: Optional[List[str]] = None
    """For group concepts: the member concept IDs. A group is expanded to its members only
    to compare it. A marking is written with the codes its author wrote, so a member
    stated beside its group is written too. A group may consume its members in a rollup,
    which then writes only the group.
    """
    scopes: Optional[List[str]] = None
    """Scope IDs this concept is visible in."""
    deprecated: Optional[StrictBool] = None
    """Whether this concept is deprecated."""
    deprecated_message: Optional[str] = Field(default=None, alias='deprecatedMessage')
    """Human-readable deprecation message."""
    deprecated_replacement: Optional[str] = Field(default=None, alias='deprecatedReplacement')
    """Concept ID that should be used instead of this deprecated concept."""
    definition: Optional[str] = None
    """Definition text from the concept's documentation block."""
    citation: Optional[str] = None
    """Where this concept came from: the provenance text the scheme records against it.

    Inert. Nothing in the engine reads it and no decision turns on it; it is what a
    reference surface shows when a reader asks why a concept is spelled the way it is.
    Published here because this projection is the only one a remote client can reach,
    and a scheme that makes the field mandatory had nowhere to put it.
    """
    guidance: Optional[str] = None
    """Usage guidance from the concept's documentation block."""
    notices: Optional[List[ConceptNotice]] = None
    """Regulatory or policy notices shown with this concept."""
    rules_referencing: Optional[List[str]] = Field(default=None, alias='rulesReferencing')
    """Human-readable summary of rules that reference this concept. Set by
    `buildSchemeView`; absent from `getConceptsInCategory`.
    """
    text_input: Optional[TextInput] = Field(default=None, alias='textInput')
    """Text-input configuration for free-text concepts."""

class ConditionResult(_WireModel):
    """One named condition evaluated against the settled marking."""

    name: str
    """Condition name supplied in `evaluateConditions`."""
    outcome: Union[Literal['holds', 'fails', 'unsettled'], str]
    """Unsettled means that the required evidence was unavailable."""

class ContentEvidenceSpan(_WireModel):
    """Evidence in the submitted document. Encoding participates in its identity."""

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Frozen offset encoding for document evidence."""
    rule: RuleReference
    """Qualified rule that produced the evidence."""
    matched: Optional[str] = None
    """Matched source text, present only in the full response profile."""

class ContextAccessCheckRequest(_WireModel):
    """Check access to a marking. Supply text, assertions or both. Additional assertions
    join the facts read from the text. Nonblank text must read as one complete valid
    marking on its own. An assertion marked `refused` is not accepted: check the marking
    text instead.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """Marking text to read using the Context's scheme."""
    assertions: Optional[List[Assertion]] = None
    """Facts to include with any facts read from `marking`."""
    user_attributes: Dict[str, Any] = Field(alias='userAttributes')
    """Attributes of the subject as defined by the access policy."""
    environment: Optional[Dict[str, Any]] = None
    """Additional values the policy reads by path. When decision audit is enabled,
    configured JSON Pointers select the required user and resource identifiers from this
    object.
    """

class ContextAccessDecisionResult(_WireModel):
    """Context envelope returned by trusted-target access checks."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: AccessDecision
    """Typed operation result."""

class ContextAccessDescribeRequirementsRequest(_WireModel):
    """Describe requirements for text, assertions or both, as on access check."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """Marking text to read using the Context's scheme."""
    assertions: Optional[List[Assertion]] = None
    """Facts to include with any facts read from `marking`."""

class ContextAccessRequirementsResult(_WireModel):
    """Context envelope returned by immutable-policy requirement description."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: AccessRequirementsDescription
    """Typed operation result."""

class ContextComponentDescriptor(_WireModel):
    """Component reference echoed in a `ContextDescription`."""

    id: str
    """Component id from the context declaration."""
    version: str
    """Requested version literal (concrete semver or 'latest')."""
    resolved_version: str = Field(alias='resolvedVersion')
    """Concrete version after `latest` resolution."""
    layers: Optional[List[ContextComponentDescriptor]] = None
    """Layers nested beneath this component, in composition order."""

class ContextCrosswalkCandidate(_WireModel):
    """One candidate of a cross-field decision a Context's crosswalk applies, as its
    handbook prints it. What picks the candidate is one sentence the engine writes, and
    every fact is written as `CrosswalkMapping` writes it. A selection reads:

    ```yaml id: shared-audience strategy: first-match candidates: - id:
    staff-and-partners disposition: carry trigger: "When Audience: Staff and Audience:
    Partners are both present" targets: ["Audience: Joint"] reason: Staff and partners
    together are the joint audience. - id: otherwise disposition: review trigger:
    "Otherwise" reason: Any other mix of audiences needs a reviewer. ```

    A candidate document may leave its disposition out to mean `carry`. The description
    always states it, so a reader never applies that default itself.
    """

    id: str
    """Stable candidate identifier within its selection."""
    disposition: Union[Literal['carry', 'review', 'omit', 'forbid'], str]
    """Treatment applied when this candidate is selected."""
    trigger: str
    """When this candidate is chosen, in one sentence: for `first-match`, the facts that
    pick it; for `most-matches`, the facts it counts; for the fallback, that it applies
    when no other candidate does.
    """
    mappings: Optional[List[CrosswalkMapping]] = None
    """Per-fact mappings that apply when this candidate is selected."""
    targets: Optional[List[str]] = None
    """Facts emitted once when this candidate is selected, written as
    `CrosswalkMapping.targets` are.
    """
    reason: str
    """Why this candidate is chosen and applied as it is."""
    authority: Optional[str] = None
    """Authority behind the candidate decision, when one exists."""
    guidance: Optional[str] = None
    """Operator guidance for the candidate decision."""
    citation: Optional[str] = None
    """Citation supporting the candidate decision."""

class ContextCrosswalkDescriptor(_WireModel):
    """One crosswalk a Context holds, with the reviewed decisions it applies.

    Read it as a sentence: this Context translates markings from the scheme `source`
    selects to the scheme `target` selects with crosswalk `id` at `version`, and these
    are its mappings and selections.

    `source` and `target` are scheme selectors, the `selector` values `describeSchemes`
    reports, not scheme ids. A view bound to one of the Context's schemes finds the
    crosswalk that reads from it by comparing selectors. The mappings and selections are
    the effective set after any crosswalk layer the Context stacks, which is the set a
    translation applies.
    """

    id: str
    """Crosswalk id, from the crosswalk document; what `translate` takes."""
    version: str
    """Concrete crosswalk version that answers in this Context."""
    name: str
    """Human-readable crosswalk name."""
    source: str
    """Selector of the scheme this crosswalk translates from."""
    target: str
    """Selector of the scheme this crosswalk translates to."""
    guidance: Optional[str] = None
    """General usage and review guidance, when the crosswalk declares it."""
    citation: Optional[str] = None
    """Primary citation for the crosswalk, when it declares one."""
    marking: Optional[str] = None
    """The crosswalk document's own overall marking, exactly as its `crosswalk.marking`
    writes it. Display only: never interpreted. Absent when the document declares none.
    """
    mappings: List[CrosswalkMapping]
    """How each source assertion translates, in declared order."""
    selections: List[ContextCrosswalkSelection]
    """Cross-field decisions, in declared order. Empty when there are none."""

class ContextCrosswalkSelection(_WireModel):
    """One cross-field decision a Context's crosswalk applies, as its handbook prints it,
    with every candidate's treatment written out.
    """

    id: str
    """Selection id, as reviewed."""
    strategy: Union[Literal['first-match', 'most-matches'], str]
    """How one candidate is chosen."""
    candidates: List[ContextCrosswalkCandidate]
    """Candidates in declared order; order breaks ties, a fallback is last."""

class ContextCrosswalkTranslateRequest(_WireModel):
    """Translate one source through a crosswalk. Supply exactly one of `marking` and
    `assertions`.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    crosswalk_id: str = Field(alias='crosswalkId')
    """Crosswalk artifact id declared by the context."""
    marking: Optional[str] = None
    """SOURCE marking text, parsed against the crosswalk's source scheme before
    translation. Provide this OR `assertions`, never both.
    """
    assertions: Optional[List[Assertion]] = None
    """SOURCE as structured assertions, for callers that already hold the parsed form.
    Provide this OR `marking`, never both.
    """

class ContextCrosswalkTranslationResult(_WireModel):
    """Context envelope returned by a directional crosswalk translation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: CrosswalkTranslationResult
    """Typed operation result."""

class ContextDescription(_ContextDescriptionMixin):
    """Response body for GET /v1/ctx/{ctxId}/{version}: decomposed context."""

    id: str
    """Context id."""
    version: str
    """Concrete context version after `latest` resolution."""
    description: Optional[str] = None
    """Optional human-readable description copied from the declaration."""
    scheme: ContextComponentDescriptor
    """The composed scheme (base of the layer stack)."""
    schemes: List[ContextSchemeDescriptor]
    """Every scheme this Context holds, primary first, each with the selector that
    addresses it.

    The scheme sub-resources under this Context take `?scheme={selector}`, and this is
    where the valid values come from. `scheme` above answers a different question: it
    names the component the Context resolved and the layers stacked on it, which is
    provenance rather than a selector.
    """
    guides: List[ContextComponentDescriptor] = Field(default_factory=list)
    """Guide components in precedence order, or omitted when none."""
    access: Optional[ContextComponentDescriptor] = None
    """Access policy component, or omitted when the context defines no access doc."""
    crosswalks: List[ContextComponentDescriptor] = Field(default_factory=list)
    """Crosswalk components in declaration order, or omitted when the context declares
    none. A crosswalk the context follows at `latest` reports here the concrete version
    that answered. This is provenance; the source and target schemes and the reviewed
    mappings are on `crosswalk/describe`.
    """

class ContextDocumentAuditRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/document/audit"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    text: str
    """Full document text to scan for markings."""
    guide_determinations: Optional[GuideDeterminationInput] = Field(default=None, alias='guideDeterminations')
    """Optional analyst decisions applied to nominations for this document."""
    response_profile: Optional[Literal['summary', 'standard', 'full']] = Field(default=None, alias='responseProfile')
    """Detail projection applied after the complete audit is evaluated."""
    document_date: Optional[str] = Field(default=None, alias='documentDate')
    """The document's date, a real calendar date as YYYY-MM-DD, which a duration in years
    counts from. Absent, such a duration is not resolved. A date that is not a real
    calendar date is refused with 400 `INVALID_INPUT` and `detail.reason` set to
    `invalid-document-date`.
    """
    actor: Optional[GuideActor] = None
    """The person applying guidance. Absent, no marking names them. An actor with an `id`
    or `name` that is empty after trimming, or that contains a control character or a
    line break, is refused with 400 `INVALID_INPUT` and `detail.reason` set to
    `invalid-actor`.
    """

class ContextDocumentAuditResult(_WireModel):
    """Resolved Context envelope returned by document audit operations."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: DocumentAuditReport
    """Typed operation result."""
    response_projection: DocumentResponseProjection = Field(alias='responseProjection')
    """Projection of the full assessment, including counts before filtering."""

class ContextDocumentDecisionRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/document/decision. The audit's members, with the
    person deciding required, and the determination to record.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    text: str
    """Full document text to scan for markings."""
    guide_determinations: Optional[GuideDeterminationInput] = Field(default=None, alias='guideDeterminations')
    """Optional analyst decisions applied to nominations for this document."""
    response_profile: Optional[Literal['summary', 'standard', 'full']] = Field(default=None, alias='responseProfile')
    """Detail projection applied after the complete audit is evaluated."""
    document_date: Optional[str] = Field(default=None, alias='documentDate')
    """The document's date, a real calendar date as YYYY-MM-DD, which a duration in years
    counts from. Absent, such a duration is not resolved. A date that is not a real
    calendar date is refused with 400 `INVALID_INPUT` and `detail.reason` set to
    `invalid-document-date`.
    """
    actor: GuideActor
    """The person deciding, as the host identified them. The runtime does not verify it.
    """
    determination: GuideFindingDetermination
    """The determination. It replaces any determination on the same finding."""

class ContextDocumentDecisionResult(_WireModel):
    """Resolved Context envelope returned by the document decision operation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: DocumentDecisionResult
    """Typed operation result."""
    response_projection: DocumentResponseProjection = Field(alias='responseProjection')
    """Projection of the full assessment, including counts before filtering."""

class ContextGuideEvaluateRequest(_WireModel):
    """Evaluate each guide's rules with its own dependencies and overrides, then roll up
    their contributions separately for each target scheme.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    selections: List[GuideSelection]
    """Selections grouped by guide. Use an empty `ruleIds` list to evaluate a named guide
    with no rules selected.
    """

class ContextGuideEvaluationResult(_WireModel):
    """Context envelope returned by guide evaluation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: EvaluationResult
    """Typed operation result."""

class ContextGuideScanRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/guide/scan"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    text: str
    """Text to scan against the context's guides."""
    guide_id: Optional[str] = Field(default=None, alias='guideId')
    """Optional guide id to scope scanning to a single guide. An id the Context does not
    hold, a blank one included, answers 404 with code `NOT_FOUND` and
    `detail.resource.kind` set to `guide`.
    """

class ContextGuideScanResult(_WireModel):
    """Context envelope returned by guide text scanning."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: List[GuideScanResult]
    """Typed operation result."""

class ContextGuideViewResult(_WireModel):
    """Context envelope returned by guide structural view."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: GuideStructuralView
    """Typed operation result."""

class ContextList(_WireModel):
    """Response body for GET /v1/ctx: the context ids this caller may use."""

    contexts: List[str]
    """Context ids the caller may use, sorted alphabetically."""

class ContextResolution(_WireModel):
    """Resolution identity shared by every branch of one Context operation."""

    context_id: str = Field(alias='contextId')
    """Resolved Context identifier."""
    requested_version: Optional[str] = Field(default=None, alias='requestedVersion')
    """The version the request named, an alias such as `latest` included, and `latest` when
    the request named none. `resolvedVersion` is the concrete version that answered.
    Absent only from a resolution produced in process without a request.
    """
    resolved_version: str = Field(alias='resolvedVersion')
    """Concrete Context version used by the operation."""
    artifacts: List[ArtifactReference]
    """Ordered artifacts participating in the composition."""

class ContextSchemeAggregateRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/aggregate"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    markings: Optional[List[str]] = None
    """Array of marking strings to aggregate. Mutually exclusive with `assertionSets`:
    supply exactly one.
    """
    assertion_sets: Optional[List[List[Assertion]]] = Field(default=None, alias='assertionSets')
    """Already-parsed assertion sets to aggregate, one inner array per marking. Skips the
    string-parse stage; the rest of the aggregate pipeline runs identically to
    `markings`. Transports marking state losslessly (scope-only assertions and capture
    values survive). Mutually exclusive with `markings`.
    """
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format the strings in `markings` are written in. For a scheme that declares
    `render.surfaces`, the view they are read as, or one of its forms, as the scheme
    document's `render.surfaces` defines them. Omitted or empty, recognition works it
    out. Refused with `assertionSets`, which carries no text to read.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The format the combined marking is rendered in. Omitted or empty, the scheme's
    default format. It selects output only. For a scheme that declares
    `render.surfaces`, an output as the scheme document's `render.surfaces` defines it.
    """
    role: Optional[Literal['whole', 'part']] = None
    """Contributor role. Defaults to `whole` for a collection of wholes. Specify `part` for
    the parts of one document. The rollup is a whole in either case.
    """
    document: Optional[AggregateDocument] = None
    """The rest of the document when the contributors are parts."""
    scope: Optional[str] = None
    """Scheme scope of the combined marking. Omit to judge every required category of the
    whole. The scope applies to the rollup only. Each contributor must satisfy its
    establishing requirements, even when empty. Ordinary category requirements apply to
    the rollup only.
    """

class ContextSchemeAggregateResult(_WireModel):
    """Context envelope returned by scheme aggregation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: AggregateResult
    """Typed operation result."""

class ContextSchemeApplyPresetRequest(_WireModel):
    """Context scheme apply-preset request."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    preset_id: str = Field(alias='presetId')
    """ID of the label preset to expand."""
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The format the expanded marking is rendered in. Omitted or empty, the scheme's
    default format. For a scheme that declares `render.surfaces`, an output as the
    scheme document's `render.surfaces` defines it.
    """

class ContextSchemeCheckCoverageRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/check-coverage"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    whole: str
    """Whole marking to check. It must cover the facts the parts require without adding
    anything the rollup cannot account for.
    """
    parts: List[str]
    """Markings of the parts the whole must cover."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """Format of `whole` and `parts`. A scheme with render surfaces accepts a view or one
    of its formats. Omit to recognize the format.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The format `rendered` is written in. Omitted or empty, the scheme's default format.
    For a scheme that declares `render.surfaces`, an output as the scheme document's
    `render.surfaces` defines it.
    """

class ContextSchemeConceptDescriptionResult(_WireModel):
    """Context envelope returned by concept description."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ConceptDescription
    """Typed operation result."""

class ContextSchemeCoverageResult(_WireModel):
    """Context envelope returned by scheme coverage checks."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: CheckCoverageResult
    """Typed operation result."""

class ContextSchemeDescriptor(_WireModel):
    """One scheme a Context holds, and the selector that addresses it.

    Read it as a sentence: this Context holds a scheme you select with `selector`, it is
    `id` at `version`, and it plays these `roles`.

    `selector` is the whole point. A Context keys its schemes locally, and a caller
    reaches a scheme by its key: an adapter's `schemes.get` takes it, and so does
    `?scheme=` on the REST surface. A caller that cannot enumerate the keys cannot reach
    anything but the primary.
    """

    selector: str
    """Context-local key that selects this scheme."""
    id: str
    """Scheme id, from the scheme document itself."""
    version: str
    """Scheme version, from the scheme document itself."""
    roles: List[Union[Literal['primary', 'crosswalk-source', 'crosswalk-target', 'additional'], str]]
    """What this scheme is to the Context. Never empty."""

class ContextSchemeDiffRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/diff"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    a: str
    """First marking string."""
    b: str
    """Second marking string."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format `a` and `b` are written in. For a scheme that declares `render.surfaces`,
    the view they are read as, or one of its forms, as the scheme document's
    `render.surfaces` defines them. Omitted or empty, recognition works it out.

    There is no output format: the response is three assertion arrays and no string, so
    nothing here renders.
    """

class ContextSchemeDiffResult(_WireModel):
    """Context envelope returned by scheme diff."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: DiffResult
    """Typed operation result."""

class ContextSchemeExplainRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/explain: the trace of a process call.

    Supply `marking` text, chosen `assertions` or both, as on process. Output lists,
    suggestions and named condition results belong to process.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """Typed text. Supply this, `assertions` or both."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format of the supplied `marking` text. For a scheme that declares
    `render.surfaces`, the view it is read as, or one of its forms, as the scheme
    document's `render.surfaces` defines them. Omitted or empty, recognition works it
    out.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The output the trace's `rendered` is written in. For a scheme that declares
    `render.surfaces`, an output as the scheme document's `render.surfaces` defines it.
    Omitted or empty, the scheme's default format, or with `render.surfaces`, the
    written surfaces' defaults for the marking's role, one alone when it writes the
    others' scopes, by the rule `render.surfaces` states for a request that names no
    output.
    """
    assertions: Optional[List[Assertion]] = None
    """The facts already chosen, settled together with what `marking` states as one
    marking.
    """
    role: Optional[Literal['whole', 'part']] = None
    """The role of this marking. Defaults to `whole`."""
    document: Optional[MarkingDocument] = None
    """The containing whole for a part or the parts a whole must cover. Omitting `parts`
    judges a whole on its own. An empty `parts` list still applies the scheme's
    document-level requirements.
    """
    scope: Optional[str] = None
    """Scheme scope to judge. If omitted, the marking must cover all required categories
    for its role. With a scope, document requirements apply to that scope and the scopes
    of the supplied facts.
    """

class ContextSchemeExplainResult(_WireModel):
    """Context envelope returned by a scheme explanation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ExplanationTrace
    """Typed operation result."""

class ContextSchemeNoticesRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/notices"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    assertions: List[Assertion]
    """Assertions from a prior process() call whose concept notices should be collected.
    """

class ContextSchemeNoticesResult(_WireModel):
    """Context envelope returned by scheme notice collection."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: List[Notice]
    """Typed operation result."""

class ContextSchemeProcessRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/process: the author's call.

    Supply typed `marking` text, `assertions` already chosen, or both. The engine
    settles them together as one marking. An empty string with assertions processes only
    those chosen facts.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """Typed text. Supply this, `assertions` or both."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format of the supplied `marking` text. For a scheme that declares
    `render.surfaces`, the view it is read as, or one of its forms, as the scheme
    document's `render.surfaces` defines them. Omitted or empty, recognition works it
    out and reports what the text was read as on `recognition.inputFormat`.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The output the result is rendered in. It selects output only: it never narrows what
    may be read. For a scheme that declares `render.surfaces`, an output as the scheme
    document's `render.surfaces` defines it.

    Omitted or empty, the scheme's default format, or with `render.surfaces`, the
    written surfaces' defaults for the marking's role, one alone when it writes the
    others' scopes, by the rule `render.surfaces` states for a request that names no
    output.
    """
    assertions: Optional[List[Assertion]] = None
    """The facts already chosen, settled together with what `marking` states as one
    marking.
    """
    role: Optional[Literal['whole', 'part']] = None
    """The role of this marking. Defaults to `whole`."""
    document: Optional[MarkingDocument] = None
    """The containing whole for a part or the parts a whole must cover. Omitting `parts`
    judges a whole on its own. An empty `parts` list still applies the scheme's
    document-level requirements.
    """
    scope: Optional[str] = None
    """Scheme scope to judge. If omitted, the marking must cover all required categories
    for its role. With a scope, document requirements apply to that scope and the scopes
    of the supplied facts.
    """
    outputs: Optional[List[str]] = None
    """The outputs to write into `renders`, each an output address spelled exactly as a key
    of `renders` is: `surface/view` for a scheme that declares `render.surfaces`, a
    format id otherwise. Omitted or empty, `renders` is empty. An address the scheme
    does not declare is refused.
    """
    suggest_for: Optional[List[str]] = Field(default=None, alias='suggestFor')
    """Category ids to answer picker options for, against the settled facts, in
    `suggestionsFor`. Omitted, nothing is suggested and the field is absent from the
    result. An id the scheme does not declare is refused.
    """
    evaluate_conditions: Optional[List[str]] = Field(default=None, alias='evaluateConditions')
    """Named conditions to evaluate on the settled marking, in order. Unknown names are
    refused.
    """

class ContextSchemeProcessResult(_WireModel):
    """Context envelope returned by scheme processing."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ProcessResult
    """Typed operation result."""

class ContextSchemeRenderRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/render"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    assertions: List[Assertion]
    """Assertions to render into a marking string."""
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The format the assertions are rendered in. Omitted or empty, the scheme's default
    format. For a scheme that declares `render.surfaces`, an output as the scheme
    document's `render.surfaces` defines it.
    """
    preservation: Optional[Literal['projection', 'full']] = None
    """What this render is being asked for. `projection` (default) renders what the format
    writes and reports the rest on `assessment`. `full` fails rather than answering when
    facts were omitted, conflicting, or unrepresentable, so a caller transporting state
    cannot receive a plausible string instead.
    """

class ContextSchemeRenderResult(_WireModel):
    """Context envelope returned by scheme rendering."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: RenderResult
    """Typed operation result."""

class ContextSchemeScanRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/scan"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    text: str
    """Text to scan for embedded markings."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format the markings in `text` are written in. For a scheme that declares
    `render.surfaces`, the view they are read as, or one of its forms, as the scheme
    document's `render.surfaces` defines them. Omitted or empty, recognition works it
    out.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The output each found marking is rendered back in. For a scheme that declares
    `render.surfaces`, an output as the scheme document's `render.surfaces` defines it.
    Omitted or empty, each marking is written as `ScanResult.defaultOutputFormat`
    describes.
    """
    document: Optional[ScanDocumentMarkings] = None
    """The markings the document carries outside `text`, for text that is one piece of a
    larger document, such as one field of a form. Whether the scheme requires a part
    marking, and so what `unmarked` reports, is judged for the document `text` and these
    markings form together. Absent, `text` is the whole document.
    """

class ContextSchemeScanResult(_WireModel):
    """Context envelope returned by scheme text scanning."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ScanOutcome
    """Typed operation result."""

class ContextSchemeSuggestForCategoriesRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/suggest-for-categories"""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    assertions: List[Assertion]
    """Supply all committed assertions. The engine checks establishing requirements on the
    settled marking before computing replacements. It normally sets aside each
    category's current choices. For a part with multiple selections, it can use them to
    determine what the enclosing whole permits.
    """
    category_ids: List[str] = Field(alias='categoryIds')
    """Category ids to produce suggestions for."""
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The format suggestion previews are rendered in. For a scheme that declares
    `render.surfaces`, an output as the scheme document's `render.surfaces` defines it.
    An empty one is the same as none.

    There is no input format: this takes a committed assertion set, never text.
    """
    scope: Optional[str] = None
    """Omit to ask about the complete marking. A named scope limits suggestions to its
    concepts and categories.
    """

class ContextSchemeSuggestForCategoriesResult(_WireModel):
    """Context envelope returned by per-category scheme suggestions: the options keyed by
    category id, the same map a process call returns in `suggestionsFor`.
    """

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: Dict[str, SuggestResult]
    """Typed operation result."""

class ContextSchemeSuggestRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/suggest: the options a picker may offer.

    The marking arrives as text in `marking` or as facts in `assertions`, exactly one of
    the two; neither or both is a 400. Presence decides, as on validate: an empty
    `marking` is text with nothing typed yet, and an empty `assertions` is facts with
    none chosen. Text typed beside facts already chosen is what process answers, with
    `suggestFor`.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """The marking as text. An empty string asks for the initial choices. Provide this or
    `assertions`, never both.
    """
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format `marking` is written in, when it is a marking string. For a scheme that
    declares `render.surfaces`, the view it is read as, or one of its forms, as the
    scheme document's `render.surfaces` defines them. Omitted or empty, recognition
    works it out. Refused with `assertions`, which carries no text to read.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The format suggestion previews are rendered in. For a scheme that declares
    `render.surfaces`, an output as the scheme document's `render.surfaces` defines it.
    An empty one is the same as none.
    """
    filter: Optional[str] = None
    """Filter string to narrow suggestions."""
    scope: Optional[str] = None
    """Omit to ask about the complete marking. A named scope limits suggestions to its
    concepts and categories.
    """
    assertions: Optional[List[Assertion]] = None
    """The marking as facts already chosen. Provide this or `marking`, never both."""
    include_gated: Optional[StrictBool] = Field(default=None, alias='includeGated')
    """Include concepts the active filter matches but a conflict with the marking forbids.
    Each comes back with `gated: true`.
    """

class ContextSchemeSuggestResult(_WireModel):
    """Context envelope returned by scheme suggestions."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: SuggestResult
    """Typed operation result."""

class ContextSchemeValidateRequest(_WireModel):
    """POST /v1/ctx/{ctxId}/{version?}/scheme/validate: the reader's call.

    Supply exactly one of `marking` and `assertions`. The engine settles the marking as
    it does on process. Both operations use the same `scope`, `role` and `document`
    semantics and return the same verdicts.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """The marking as text. Provide this or `assertions`, never both."""
    assertions: Optional[List[Assertion]] = None
    """The marking as facts as stated: what a document or an author states, before any
    engine settled them. Never the `assertions` of an earlier result, which are settled
    already and can read valid where the text they came from did not. Provide this or
    `marking`, never both.
    """
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """The format of the supplied `marking` text. For a scheme that declares
    `render.surfaces`, the view it is read as, or one of its forms, as the scheme
    document's `render.surfaces` defines them. Omitted or empty, recognition works it
    out and reports what the text was read as on `recognition.inputFormat`. Refused with
    `assertions`, which carries no text to read.
    """
    output_format: Optional[str] = Field(default=None, alias='outputFormat')
    """The output the result is rendered in. It selects output only: it never narrows what
    may be read. For a scheme that declares `render.surfaces`, an output as the scheme
    document's `render.surfaces` defines it.

    Omitted or empty, the scheme's default format, or with `render.surfaces`, the
    written surfaces' defaults for the marking's role, one alone when it writes the
    others' scopes, by the rule `render.surfaces` states for a request that names no
    output.
    """
    role: Optional[Literal['whole', 'part']] = None
    """The role of this marking. Defaults to `whole`."""
    document: Optional[MarkingDocument] = None
    """The containing whole for a part or the parts a whole must cover. Omitting `parts`
    judges a whole on its own. An empty `parts` list still applies the scheme's
    document-level requirements.
    """
    scope: Optional[str] = None
    """Scheme scope to judge. If omitted, the marking must cover all required categories
    for its role. With a scope, document requirements apply to that scope and the scopes
    of the supplied facts.
    """

class ContextSchemeValidateResult(_WireModel):
    """Context envelope returned by scheme validation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ValidateResult
    """Typed operation result."""

class ContextSchemeViewResult(_WireModel):
    """Context envelope returned by scheme structural view."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: SchemeStructuralView
    """Typed operation result."""

class ContextVersions(_WireModel):
    """Response body for GET /v1/ctx/{ctxId}: versions for a given context id."""

    id: str
    """Echoed context id."""
    versions: List[str]
    """Every installed version the caller may use, sorted highest-first."""

class CrosswalkCompletedTranslationResult(_WireModel):
    """Translation that reached target-scheme processing."""

    crosswalk: ArtifactReference
    """Crosswalk artifact used for the operation."""
    source_scheme: ArtifactReference = Field(alias='sourceScheme')
    """Source scheme artifact."""
    target_scheme: ArtifactReference = Field(alias='targetScheme')
    """Target scheme artifact."""
    source: ValidateResult
    """What validate answers for the source marking: its facts, whether it stands, and how
    it was read. A translation reads the source; it does not correct it, so the answer
    carries no fix paths.
    """
    outcomes: List[CrosswalkOutcome]
    """Ordered treatment of every source assertion."""
    selections: List[CrosswalkSelectionOutcome]
    """Cross-field candidate chosen for every declared selection."""
    target: ValidateResult
    """What validate answers for the target marking, built only from the carried
    assertions. Nothing was read, so it has no `recognition`.
    """
    status: Literal['complete', 'partial', 'invalid-source']
    """Completion state after source and target processing."""

class CrosswalkDescription(_WireModel):
    """Response body for GET /v1/ctx/{ctxId}/{version?}/crosswalk/describe: every crosswalk
    the context holds.

    A dedicated read rather than a member of the context description, because a
    crosswalk's reviewed mappings run to tens of kilobytes and every client reads the
    description when it connects, translating or not.
    """

    crosswalks: List[ContextCrosswalkDescriptor]
    """Every crosswalk in the context, in declaration order."""

class CrosswalkForbiddenTranslationResult(_WireModel):
    """Translation aborted before target processing by one or more prohibitions."""

    crosswalk: ArtifactReference
    """Crosswalk artifact used for the operation."""
    source_scheme: ArtifactReference = Field(alias='sourceScheme')
    """Source scheme artifact."""
    target_scheme: ArtifactReference = Field(alias='targetScheme')
    """Target scheme artifact."""
    source: ValidateResult
    """What validate answers for the source marking: its facts, whether it stands, and how
    it was read. A translation reads the source; it does not correct it, so the answer
    carries no fix paths.
    """
    outcomes: List[CrosswalkOutcome]
    """Ordered treatment of every source assertion."""
    selections: List[CrosswalkSelectionOutcome]
    """Cross-field candidate chosen for every declared selection."""
    forbidden_by: List[CrosswalkForbidMatch] = Field(alias='forbiddenBy')
    """Every matched prohibition, in deterministic evaluation order."""
    status: Literal['forbidden']
    """Terminal hard-stop state."""

class CrosswalkMapping(_WireModel):
    """One mapping of a Context's crosswalk, as its handbook prints it. The engine writes
    each side from the schemes' own category and concept names, so the row reads without
    the crosswalk document and carries no ids a program could load back in as a
    crosswalk. A row reads:

    ```yaml id: handling-open source: "Handling: Open" targets: ["Audience: Everyone"]
    disposition: carry reason: Open handling means anyone may read it in the partner
    scheme. ```

    That is: "Handling: Open carries to Audience: Everyone, because open handling means
    anyone may read it in the partner scheme."
    """

    id: str
    """Stable identifier the mapping was reviewed under."""
    source: str
    """The source fact this mapping decides, written `Category: Concept` in the source
    scheme's names. A value-bearing concept shows its value in parentheses, such as
    `Review date: Date (2030-01-01)`.
    """
    targets: Optional[List[str]] = None
    """The target facts, one per entry, written as `source` is in the target scheme's
    names. A target that copies the source's value says so, such as `Review date: Date
    (value copied)`. `carry` emits every entry; `review` proposes them. Absent for
    `omit` and `forbid`, which have none.
    """
    disposition: Union[Literal['carry', 'review', 'omit', 'forbid'], str]
    """Whether the fact is carried, reviewed, omitted, or forbids translation."""
    reason: str
    """Why the mapping decides as it does."""
    authority: Optional[str] = None
    """Authority or reviewed source behind the mapping, when one exists."""
    guidance: Optional[str] = None
    """Operator guidance for applying or reviewing this mapping."""
    citation: Optional[str] = None
    """Citation supporting this mapping decision."""

class CrosswalkMappingForbidMatch(_WireModel):
    """A per-assertion mapping that prohibited a crosswalk translation."""

    kind: Literal['mapping']
    """A per-assertion mapping prohibited the translation."""
    mapping_id: str = Field(alias='mappingId')
    """Stable mapping id."""
    source: AssertionReference
    """Source assertion that matched the mapping."""
    reason: str
    """Human-readable basis for the prohibition."""
    authority: Optional[str] = None
    """Authority copied from the mapping, when declared."""
    guidance: Optional[str] = None
    """Operator guidance copied from the mapping, when declared."""
    citation: Optional[str] = None
    """Supporting citation copied from the mapping, when declared."""

class CrosswalkOutcome(_WireModel):
    """Per-assertion decision produced by a crosswalk translation."""

    source: AssertionReference
    """Source assertion considered by the crosswalk."""
    mapping_id: Optional[str] = Field(default=None, alias='mappingId')
    """Matched mapping id, absent when no mapping covers the assertion. On a `not-selected`
    outcome, `<selection>:<candidate>` names the candidate that lost.
    """
    disposition: Union[Union[Literal['carry', 'review', 'omit', 'forbid'], str], Literal['unmapped'], Literal['not-selected']]
    """Mapping decision, `unmapped` when the artifact has no rule, or `not-selected` when
    the assertion is covered only by a selection candidate that lost.

    `not-selected` is not an `omit`. An `omit` is a reviewed decision to drop the
    assertion. `not-selected` says a selection chose a different candidate, so nothing
    decided this assertion on its own. Like an `omit` it emits no targets and leaves the
    translation settled.
    """
    targets: List[AssertionReference]
    """Emitted targets for `carry`, proposed targets for `review`."""
    reason: str
    """Reviewable explanation of the decision."""
    authority: Optional[str] = None
    """Authority copied from the mapping, when declared."""
    guidance: Optional[str] = None
    """Operator guidance copied from the mapping, when declared."""
    citation: Optional[str] = None
    """Supporting citation copied from the mapping, when declared."""

class CrosswalkSelectionForbidMatch(_WireModel):
    """A selected cross-field candidate that prohibited a crosswalk translation."""

    kind: Literal['selection-candidate']
    """A selected cross-field candidate prohibited the translation."""
    selection_id: str = Field(alias='selectionId')
    """Selection definition id."""
    candidate_id: str = Field(alias='candidateId')
    """Selected candidate id."""
    sources: List[AssertionReference]
    """Source assertions explicitly covered by the candidate."""
    reason: str
    """Human-readable basis for the prohibition."""
    authority: Optional[str] = None
    """Authority copied from the candidate, when declared."""
    guidance: Optional[str] = None
    """Operator guidance copied from the candidate, when declared."""
    citation: Optional[str] = None
    """Supporting citation copied from the candidate, when declared."""

class CrosswalkSelectionOutcome(_WireModel):
    """Selected branch of one cross-field crosswalk decision."""

    selection_id: str = Field(alias='selectionId')
    """Selection definition id."""
    candidate_id: str = Field(alias='candidateId')
    """Candidate chosen by the selection strategy."""
    disposition: Union[Literal['carry', 'review', 'omit', 'forbid'], str]
    """Treatment applied by the selected candidate."""
    targets: List[AssertionReference]
    """Targets emitted for `carry`, or proposed for `review`."""
    reason: str
    """Human-readable basis copied from the selected candidate."""
    authority: Optional[str] = None
    """Authority copied from the selected candidate, when declared."""
    guidance: Optional[str] = None
    """Operator guidance copied from the selected candidate, when declared."""
    citation: Optional[str] = None
    """Supporting citation copied from the selected candidate, when declared."""

class DiffResult(_WireModel):
    """Comparison of two assertion sets: which assertions were added, removed, or shared.
    """

    added: List[Assertion]
    """Assertions in the second marking and not the first. They are marked `refused` when
    the second marking does not stand.
    """
    common: List[Assertion]
    """Assertions in both markings, as the first marking holds them. Concept and category
    decide sameness; confidence, source and value are not compared. They are marked
    `refused` when either marking does not stand.
    """
    removed: List[Assertion]
    """Assertions in the first marking and not the second. They are marked `refused` when
    the first marking does not stand.
    """

class DisplayedAssertion(_WireModel):
    """One settled assertion and the text that represents it to a reader."""

    assertion: Assertion
    """The complete assertion, including its source and confidence."""
    display: str
    """Resolved form to show when explaining the requirement."""

class DocumentAuditReport(_WireModel):
    """Authored structural and analyst-determined guide audit of one document."""

    marking_requirements: DocumentMarkingRequirements = Field(alias='markingRequirements')
    """Evaluated canonical marking requirements, independent of discovered evidence."""
    whole: Optional[str]
    """First authored whole with its associated surfaces combined, or null when absent.
    """
    wholes: List[DocumentWholeOccurrence]
    """Every authored document-wide marking occurrence."""
    whole_validation: Optional[MarkingValidation] = Field(alias='wholeValidation')
    """How the first authored whole was judged, as a whole that must cover the authored
    parts that read as markings, with the facts it states. Null when the document has no
    authored whole.
    """
    parts: List[DocumentPartAssessment]
    """Authored part markings and their governed regions."""
    whole_covers_parts: Optional[CheckCoverageResult] = Field(alias='wholeCoversParts')
    """Authored whole coverage of authored parts."""
    unmarked_spans: List[DocumentUnmarkedSpan] = Field(alias='unmarkedSpans')
    """Text no part marking governs. Empty under a scheme with no parts."""
    procedural_flags: List[str] = Field(alias='proceduralFlags')
    """Stable authored-procedure findings."""
    overall_verdict: Union[Literal['pass', 'inadequate-coverage', 'procedural-gap', 'mixed', 'unmarked'], str] = Field(alias='overallVerdict')
    """Verdict derived only from authored structural dimensions."""
    vocabulary: Optional[Dict[str, Term]]
    """Scheme-provided display vocabulary."""
    document_digest: str = Field(alias='documentDigest')
    """SHA-256 digest of the exact accepted UTF-8 document bytes."""
    guide_assessment: Optional[DocumentGuideAssessment] = Field(alias='guideAssessment')
    """Guide compilation dimension, or null when no guide applies."""
    limitations: List[AssessmentLimitation]
    """Document-level assessment limitations. With scope `guide`, a code is one of:

    - `duration-not-resolved`: a rule states a duration in years and there is no
      `documentDate`, counting it passes the last year a date can name, or the scheme's
      provenance names no concept for that kind of duration.
    - `duration-not-combined`: a rule that applies states no duration and its outcome
      states no end, its outcome states an end other than its duration, or it states a
      duration and its own outcome does not meet the scheme's provenance `when` though
      the marking does.
    - `basis-not-combined`: rules of more than one guide, and no concept for several.
    - `fact-not-written`: the guidance or the record states a fact in a category that no
      output the scheme declares writes, so no text shows it. A fact the scheme infers,
      repairs or fills by default is not reported. The reason names the category.

    Each rule's duration is a fact of its own outcome, and the scheme's rollup combines
    the outcomes. Where the rollup cannot tell ends apart it keeps every one, and the
    scheme's own checks judge the surface that writes them. A duration limitation makes
    the surface that writes the duration not valid, so no valid surface carries an end
    that could not be worked out.
    """

class DocumentDecisionResult(_WireModel):
    """The outcome of recording a decision on a guide finding."""

    recorded: StrictBool
    """True only when the runtime's audit log wrote and synced the record. An in-process
    engine and a runtime with no audit log answer false.
    """
    record: GuideDecisionRecord
    """The record, always in full whatever the response profile. When `recorded` is false
    it is what the runtime would keep.
    """
    report: DocumentAuditReport
    """The audit with the decision applied."""

class DocumentGuideAssessment(_WireModel):
    """Guide dimension of a document audit."""

    status: Union[Literal['not-evaluated', 'no-findings', 'pending-determination', 'determined-sufficient', 'determined-insufficient'], str]
    """Conservative status of the determined compilation: `determined-insufficient` when
    any unit, whole or part, is not covered.
    """
    guides: List[GuideSummary]
    """Every guide the audit searched, in the order the Context holds them."""
    nomination_count: int = Field(alias='nominationCount')
    """Number of lexical nominations."""
    unresolved_count: int = Field(alias='unresolvedCount')
    """Number of nominations the author still has to answer, as
    `GuideContentEvaluation.unresolvedFindingIds` defines them.
    """
    accepted_count: int = Field(alias='acceptedCount')
    """Number of accepted nominations."""
    rejected_count: int = Field(alias='rejectedCount')
    """Number of rejected nominations."""
    evidence_span_count: int = Field(alias='evidenceSpanCount')
    """Number of evidence spans."""
    evaluation: Optional[GuideContentEvaluation] = None
    """Evidence and unit detail, omitted by the summary profile."""
    unit_coverage: List[GuideUnitCoverage] = Field(alias='unitCoverage')
    """Determined/projected coverage for each evaluation unit."""
    determined_required_whole: Optional[GuideCompiledResult] = Field(alias='determinedRequiredWhole')
    """Whole-document requirement from accepted/manual facts."""
    projected_required_whole: Optional[GuideCompiledResult] = Field(alias='projectedRequiredWhole')
    """Advisory whole-document requirement including unresolved facts."""
    determined_whole_coverage: Optional[CheckCoverageResult] = Field(alias='determinedWholeCoverage')
    """Authored whole coverage of the determined requirement, compared on the facts its own
    output writes, as `GuideUnitCoverage` describes. The whole is covered only when
    every occurrence of it meets the requirement. Null in two cases: there is no
    determined requirement, or there is one and an authored whole cannot be read, so it
    cannot be compared with the compiled marking. A client tells them apart by
    `determinedRequiredWhole`, which is null in the first case, and by `status`, which
    is `not-evaluated` in the second.
    """
    projected_whole_coverage: Optional[CheckCoverageResult] = Field(alias='projectedWholeCoverage')
    """Authored whole coverage of the projected requirement, compared as
    `determinedWholeCoverage` is. Null in the same two cases, judged against
    `projectedRequiredWhole`.
    """

class DocumentMarkingRequirements(_WireModel):
    """Marking requirements evaluated for this document. A whole is required only when its
    block says so; part is false under a scheme with no parts.
    """

    whole_categories: Optional[List[str]] = Field(default=None, alias='wholeCategories')
    """Category ids required by the whole and document requirements that apply to this
    document, including categories already satisfied. Omitted when none apply.
    """
    whole: StrictBool
    """Whether an authored document-wide marking is required."""
    part: StrictBool
    """Whether authored part markings are required for document text."""

class DocumentPartAssessment(_WireModel):
    """A part marking, the region it governs in UTF-8 bytes of the submitted document, and
    the judgment of the marking itself.
    """

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    marking: str
    """The part marking as the document writes it."""
    text: Optional[str] = None
    """The text the part marking governs. Omitted outside the full response profile."""
    unit_id: str = Field(alias='unitId')
    """The unit id of the part, `part-` followed by its one-based position in the document.
    Guide results for the part carry the same id.
    """
    validation: MarkingValidation
    """How the part marking was judged, with the facts it states."""

class DocumentPassage(_WireModel):
    """UTF-8 byte range of the full paragraphs holding the evidence in the submitted
    document. Findings of one rule whose passages overlap are one finding.
    """

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    text: Optional[str] = None
    """The passage's text, present in the standard and full response profiles."""

class DocumentResponseCounts(_WireModel):
    """Counts the full, unprojected semantic result of a document operation."""

    nominations: int
    """Number of lexical nominations."""
    evidence_spans: int = Field(alias='evidenceSpans')
    """Number of evidence spans."""
    guide_units: int = Field(alias='guideUnits')
    """Number of evaluated guide units."""

class DocumentResponseProjection(_WireModel):
    """Describes the explicit projection applied after full evaluation."""

    profile: Union[Literal['summary', 'standard', 'full'], str]
    """Requested response detail profile."""
    details_complete: StrictBool = Field(alias='detailsComplete')
    """True only when the full profile returned every detail."""
    omitted_fields: List[str] = Field(alias='omittedFields')
    """Paths to fields the profile omits, relative to the response envelope. Each path uses
    JSON Pointer escaping. A segment consisting of `*` matches every index of the array
    at that position in the path.
    """
    counts: DocumentResponseCounts
    """Counts from the full result before projection."""

class DocumentUnmarkedSpan(_WireModel):
    """A UTF-8 byte range of the submitted document that one part marking would govern,
    with no marking present.
    """

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    unit_id: str = Field(alias='unitId')
    """`unmarked-` followed by the span's one-based position among the unmarked spans.
    Guide results for the span carry the same id.
    """
    text: Optional[str] = None
    """Authored text, omitted outside the full response profile."""

class DocumentWholeOccurrence(_WireModel):
    """A whole marking at its UTF-8 byte range in the submitted document."""

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    surfaces: Optional[List[DocumentWholeSurface]] = None
    """Separately located surfaces associated with this occurrence. Each has its own byte
    range in the original document. Omitted when empty.
    """
    marking: str
    """The whole marking as the document writes it."""

class DocumentWholeSurface(_WireModel):
    """One surface of a whole marking at its UTF-8 byte range in the document."""

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    scope: str
    """Scheme scope this surface writes."""
    marking: str
    """Text of this surface as written."""

class EachAffix(_WireModel):
    """Affix written around every value of a field, rather than once around all of them.
    """

    prefix: Optional[str] = None
    """Written before each value."""
    suffix: Optional[str] = None
    """Written after each value."""

class EmbeddedMarkingStyle(_WireModel):
    """One way a marking can appear embedded inside free text, e.g. a parenthesized short
    form like "(H)" at the start of a paragraph. A scheme may declare multiple styles;
    all are matched during scanning.
    """

    pattern: str
    """RegExp source (no flags) whose first capture group is the raw marking text. Example:
    `\\(([^)]+)\\)` for a marking in parentheses.
    """
    template: str
    """Template used when inserting a new embedded marking. Must include the literal token
    "{marking}" where the rendered marking is substituted. Example: "({marking}) ".
    """
    auto_insert: Optional[Literal['every-paragraph']] = Field(default=None, alias='autoInsert')
    """"every-paragraph" when the scheme's parts lead every paragraph (`part.leads`). A
    host prompts on each new paragraph only when set. Document audit needs reader
    evidence before treating an unread wrapper as an attempted part marking.
    """

class ErrorDetail(_WireModel):
    """A request location, resource or operation-specific reason for a refusal."""

    reason: Optional[str] = None
    """Open set of reasons within a code. For an unfamiliar reason, use the code. A missing
    request member has reason `required` (400). An undeclared member or parameter has
    reason `undeclared-field`. A repeated JSON key or query parameter has reason
    `duplicate-key`. Both return 400. Use `field` for a body member and `parameter` for
    a query or path parameter.

    Both document operations can return 400 `INVALID_INPUT` with `empty-document`,
    `invalid-document-date`, `invalid-actor`, `invalid-reason`,
    `conflicting-guide-determination`, `conflicting-manual-selection` or
    `manual-selection-duplicates-finding`. Only a decision can return `unknown-finding`
    (400). Both operations return `stale-manual-selection` with 409 `CONFLICT`.
    """
    field: Optional[str] = None
    """JSON Pointer into the request body. For a missing member, the pointer names where
    that member was required.
    """
    parameter: Optional[str] = None
    """Name of the query or path parameter at fault."""
    resource: Optional[ErrorResource] = None
    """Resource named by the request, when its identity may be disclosed."""
    limit: Optional[str] = None
    """Work ceiling reached, when known. Values include `input-length`, `transitions`,
    `lookups`, `live-states` and `sweep`.
    """

class ErrorResponse(_WireModel):
    """An HTTP error. The response header `X-Request-Id` identifies this call. A refusal
    before routing uses a constant `NOT_FOUND` body without detail.
    """

    code: str
    """Stable, open classification. Clients must accept unfamiliar codes. Current codes are
    `INVALID_INPUT` (400), `NOT_FOUND` (404), `METHOD_NOT_ALLOWED` (405), `CONFLICT`
    (409), `BODY_LIMIT` or `WORK_LIMIT` (413), `MISSING_COMPONENT` (422), `RATE_LIMITED`
    (429), `INTERNAL` (500), `UNAVAILABLE` (503) and `TIMEOUT` (504).
    """
    message: str
    """Human-readable explanation. Use `code` and `detail` for program decisions."""
    detail: Optional[ErrorDetail] = None
    """Structured information safe to disclose to this caller."""
    retry_after: Optional[int] = Field(default=None, alias='retryAfter')
    """Seconds until the rate-limit window resets. On 429 this matches `Retry-After`.
    Follow the header when retrying a request.
    """

class EvaluationResult(_WireModel):
    """Evaluation of the caller's selections across the named guides."""

    active_computed_rules: List[GuideRule] = Field(alias='activeComputedRules')
    """The computed rules whose `when` condition the selection satisfied."""
    breakdown: List[GuideBreakdownEntry]
    """One entry per evaluated rule: for each guide, its selected rules, then its computed
    rules.
    """
    contributing_breakdown: List[GuideBreakdownEntry] = Field(alias='contributingBreakdown')
    """Entries in `breakdown` that contributed to a target marking."""
    selected_rules: List[GuideRule] = Field(alias='selectedRules')
    """The selected rules that were evaluated. Rules with a `when` condition are computed,
    not selected, and are not listed here.
    """
    targets: List[GuideTargetResult]
    """One result per target scheme with contributions, in the order each scheme first
    contributes. Empty when no rule contributed a marking.
    """

class ExplanationTrace(_WireModel):
    """Full pipeline trace for one marking: parse input, repairs applied, inferences drawn,
    validation errors, and the final output.

    What `explain` returns, and nothing else. It takes what `process` takes and answers
    why the engine settled the marking the way it did, step by step. No other result
    carries it, because their callers want the answer rather than the working. Debug
    tools use this to explain why a marking was accepted or rejected. `repairs` lists
    each repair rule that fired and the before/after strings. `inferences` lists each
    inference rule that added a concept and the reason text.
    """

    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color of the settled marking, when available."""
    entries: List[TraceEntry]
    """Every step the pipeline took, in the order it took them."""
    explanations: Optional[List[AggregateExplanation]] = None
    """How `document.parts` combined for comparison with the whole. Omitted when the engine
    made no rollup decisions for those parts.
    """
    final_assertions: List[Assertion] = Field(alias='finalAssertions')
    """The assertions the pipeline settled on, listed in print order as a validate result's
    `assertions` are.
    """
    inferences: List[TraceInference]
    """Each concept an inference rule added, in the order added."""
    input: str
    """The marking text the explanation was asked for, as given."""
    rendered: str
    """The settled marking, written in the output format."""
    repairs: List[TraceRepair]
    """Each repair rule that rewrote the input, in the order applied."""
    scheme_id: str = Field(alias='schemeId')
    """The id of the scheme the marking was read against."""
    validation_errors: List[TraceValidationIssue] = Field(alias='validationErrors')
    """The constraints the settled marking violates."""

class Fix(_WireModel):
    """A whole marking the engine has proven clears the errors in `resolves` and adds none.
    The engine reads the replacement back and judges it the same way as the original.
    The marking becomes valid when the fix clears every error. A fix may leave errors
    for the author to address.
    """

    adds: List[AssertionReference]
    """Concepts introduced by the correction."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color of the proposed marking, when the scheme supplies one."""
    keeps: List[AssertionReference]
    """Concepts of the author's marking this fix keeps."""
    message: str
    """What this fix does, in words."""
    removes: List[AssertionReference]
    """Concepts of the author's marking this fix removes because an error names them."""
    rendered: str
    """The complete corrected marking, verified by reading it back. For a wrapped scan
    occurrence this replaces the inner text only.
    """
    resolves: List[str]
    """The `ValidationError.id` of each error this fix clears, in report order. Read these
    ids against the originating report. For a scan match that is its nested validation,
    and for an unread mark it is the mark itself. An error left standing by this fix can
    still have a fix of its own.
    """

class FormatHeaderAssociation(_WireModel):
    """A concept that heads the values of another category, resolved to the list it heads.

    A format writes some categories as a named heading followed by the values it
    introduces. The pairing is the one the scheme declares: the heading is a concept
    whose `list` names the category. The format supplies only the position. A concept
    written beside values that are not its list is not a heading and is not published
    here.
    """

    concept: str
    """The concept written as the heading."""
    header_category: str = Field(alias='headerCategory')
    """The category the heading concept is asserted in."""
    category: str
    """The category whose values the heading introduces."""
    position: Union[Literal['prefix', 'suffix'], str]
    """Whether the heading is written before or after the values it heads."""

class FormatSyntax(_WireModel):
    """A format's encoding: which framing it uses, and nothing about the settings that
    framing takes, which are authoring content.
    """

    type: Union[Literal['text'], Literal['xml-attributes']]
    """The framing this format writes its text in."""

class FormatView(_WireModel):
    """A format as the server describes it: what it writes and how it lays a marking out,
    not how it is built.

    A format's field tree is authoring content. It stays server-side, because the
    operations that need it (recognition, rendering, repair) are server operations, and
    a client that held the tree would be holding a second implementation of them. What a
    client legitimately needs is enough to name a format in a request, to label it in a
    picker, and to place a marking's parts itself: the resolved layout
    `RenderFormatLayout` describes, plus how the text is framed.

    The same shape whether a local engine or a remote client answers.
    """

    id: str
    """The output this entry describes, named by callers choosing an output format. For a
    scheme without `render.surfaces` it is a format id, which callers also name as an
    input format.

    For a scheme with them it is an output address, `surface/view`, and the layout
    described is the one that view's base format writes; a view with cases describes its
    base format. A view entry's `categoryOrder` and per-category maps cover only the
    categories its surface owns, so two views over one multi-surface format describe
    different category sets. A caller may also name the address as an input format, and
    `RenderConfigDoc.surfaces` says which forms that reads. Recognition reports the view
    it read the text as in `recognition.inputFormat`, the same address. These entries
    describe views; a view's forms are not entries of their own, and `roleFormats` lists
    them by role.
    """
    surface: str
    """Render surface this output writes. Its id names the corresponding scheme scope.
    """
    output_view: Optional[str] = Field(default=None, alias='outputView')
    """The view part of `id`, for a scheme that declares `render.surfaces`. It holds the
    plain view id, not the percent-encoded form `id` carries. Not a concept spelling
    view; that is `view`. Absent for a scheme whose formats are its outputs.
    """
    default_for: Optional[List[Union[Literal['whole', 'part'], str]]] = Field(default=None, alias='defaultFor')
    """For a scheme that declares `render.surfaces`, the roles this view is its surface's
    default for: the roles a marking is written in this view for when a request names
    none. A surface whose `default` is one view id lists both roles on that view. A
    surface with a default per role lists `whole` on the whole's view and `part` on the
    part's, both on one view when they are the same. Empty on the surface's other views,
    so a picker filling a part field finds the part default on any surface. Absent for a
    scheme whose formats are its outputs, which has one default, `defaultOutputFormat`.
    """
    role: Optional[Union[Literal['whole', 'part'], str]] = None
    """For a scheme that declares `render.surfaces`, the role of the markings this view is
    a view of, as the view declares it. Text read as this view is a marking of this
    role. Absent for a view with no role, and for a scheme whose formats are its
    outputs.
    """
    mode: Union[Literal['inline', 'block'], str]
    """Layout: `inline` runs the fields together, `block` puts each on its own line."""
    view: Optional[str] = None
    """Default concept view for fields that do not name one."""
    prefix: Optional[str] = None
    """Written once before the nonempty whole, when it is written unconditionally."""
    suffix: Optional[str] = None
    """Written once after the nonempty whole, when it is written unconditionally."""
    separator: Optional[str] = None
    """What this format writes between two adjacent categories by default."""
    category_order: List[str] = Field(alias='categoryOrder')
    """The categories this format writes, in the order it writes them."""
    category_separators: Optional[Dict[str, str]] = Field(default=None, alias='categorySeparators')
    """What is written between two values of one category, keyed by category id. A category
    absent from the map writes its values with no separator.
    """
    separator_before: Optional[Dict[str, str]] = Field(default=None, alias='separatorBefore')
    """What is written immediately before a category, keyed by category id, with the
    format's per-boundary joins already applied. The first category in `categoryOrder`
    has nothing before it and is absent.

    The joins are resolved rather than published raw: a join names the two fields it
    sits between, and a field is a tree node a UI does not have.
    """
    category_views: Optional[Dict[str, str]] = Field(default=None, alias='categoryViews')
    """The concept view a category is written in, keyed by category id, where it differs
    from the format's own `view`.

    A field may write in a view of its own, which is how one format writes a control in
    its short spelling beside a level in its spelled-out one. A category absent from the
    map is written in the format's view.
    """
    category_tiers: Optional[Dict[str, List[TierComposition]]] = Field(default=None, alias='categoryTiers')
    """How a category's tiered concepts compose into one token, keyed by category id,
    outermost tier first.

    A concept of a lower tier does not stand beside the one it belongs to; it attaches
    to it, and what goes between them is the attachment rather than the category's own
    separator. A category absent from the map writes its values as plain values.

    The resolved `TierComposition` the scheme model already carries, not a second shape
    saying the same thing: what a surface needs here is what a field was authored with,
    and one representation is what keeps the two answers from drifting.
    """
    category_each: Optional[Dict[str, EachAffix]] = Field(default=None, alias='categoryEach')
    """What is written around every single value of a category, keyed by category id, as
    opposed to once around all of them.

    A category whose values each carry a marker of their own is written by a field that
    declares `each`, and the marker belongs to the value rather than to the list: a
    surface placing three values with a separator between them writes the affix three
    times and the separator twice. A category absent from the map writes its values
    bare.

    Unconditional by construction. Unlike the format's own `prefix` and `suffix`, which
    are parts that may each sit behind a condition and are published only where they do
    not, `each` is two plain strings with nowhere for a condition to be written, so
    nothing here is left out.
    """
    headers: Optional[List[FormatHeaderAssociation]] = None
    """Headings this format writes, paired with the lists they head."""
    phrases: Optional[List[Dict[str, Any]]] = None
    """Phrases the scheme declares a written form for, in any format, that this format
    writes, each with the text this format writes for it.
    """
    syntax: Optional[FormatSyntax] = None
    """Encoding. Absent means plain text."""

class GuideActor(_ClosedOnConstruction):
    """The person the host identified as applying guidance. The host takes it from its
    sign-in; it is never typed into the document. The runtime does not verify it: it is
    the person as the host identified them, and the runtime's own audit entry for a
    decision also binds the authenticated caller.

    The runtime refuses an actor whose `id` or `name` is empty after trimming, or
    contains a control character or a line break, with 400 `INVALID_INPUT` and
    `detail.reason` set to `invalid-actor`. It sets no limit on their length beyond the
    deployment's request body limit.
    """

    id: str
    """The identifier the host knows the person by."""
    name: str
    """The person's name, and position where the host has it, as a marking writes it."""

class GuideBasis(_WireModel):
    """One basis a marking rests on, and the rule that supplied it."""

    citation: str
    """The rule as a marking cites it: the guide's citation, then its word for a rule and
    the rule's reference when the rule has one.
    """
    rule: RuleReference
    """The rule the basis came from."""

class GuideBreakdownEntry(_WireModel):
    """Per-rule breakdown in a guide evaluation result."""

    rule: RuleReference
    """Qualified rule whose outcome was evaluated."""
    outcome: GuideRuleOutcome
    """Rule outcome evaluated by the guide engine."""
    is_computed: StrictBool = Field(alias='isComputed')
    """Whether the rule was activated from other guide facts."""
    was_overridden: StrictBool = Field(alias='wasOverridden')
    """Whether an active rule replaced this rule's outcome."""
    overridden_by: Optional[RuleReference] = Field(default=None, alias='overriddenBy')
    """Qualified overriding rule when this outcome was replaced."""

class GuideCompiledDetail(_WireModel):
    """Full guide and scheme breakdown retained by the full response profile."""

    evaluation: EvaluationResult
    """Complete guide evaluation breakdown."""
    process: ValidateResult
    """What validate answers for the compiled assertions: the facts settled, whether they
    stand, and why not. A compiled marking is checked, not corrected, so it carries no
    fix paths.
    """

class GuideCompiledResult(_WireModel):
    """Deterministic guide compilation for one authority basis and unit."""

    explanations: Optional[List[AggregateExplanation]] = None
    """Explanations of the combined result in scheme order."""
    assertions: List[Assertion]
    """Effective compiled assertions, listed in print order as a validate result's are.
    They cover every surface, so they are marked `refused` when the marking does not
    stand on any of them, even where `valid` says its own text does.
    """
    rendered: str
    """The marking's own text: the facts its own output writes. For a scheme that declares
    `render.surfaces`, the own output is the default scope's surface in the view the
    marking's role takes there, which writes the facts of that scope its formats bind.
    For a scheme that declares one format for every marking, it is that format, which
    writes every category it binds, whatever the category's scope. A view's case writes
    only where it holds for the marking's facts. Facts another declared output writes
    are in `surfaces`; a fact the guidance or the record states that no declared output
    writes is reported as the limitation `fact-not-written`. Empty when the own output
    writes none of the marking's facts.
    """
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color when the scheme supplies one."""
    valid: StrictBool
    """Whether the marking's own text stands: no entry of `errors` is an error, as
    `ValidateResult.valid` defines it. Each entry of `surfaces` carries its own, so a
    host can tell an output that stands from one that does not. `detail.process` judges
    every fact and keeps every error.
    """
    errors: List[ValidationError]
    """The errors about what the marking's own output writes: an error whose category is
    one it writes, that names a concept of such a category, or that breaks a scheme rule
    whose condition or action names such a category, and an error that names no category
    and no concept. An error that no entry of `surfaces` reports is reported here too,
    so every error of the judgment stands against some output.
    """
    warnings: List[Warning]
    """Non-fatal scheme-processing warnings."""
    surfaces: List[RenderedSurface]
    """Each other scope whose output writes a fact of the marking, such as a record of
    authority, written and judged as that scope, in scheme order. For a scheme that
    declares `render.surfaces`, a scope's output is its surface in its default view. For
    a scheme that declares one format for every marking, it is the first other format
    whose surfaces name the scope and leave out the default scope. A category default
    the scheme fills there counts, as the scheme's own rendering writes it.
    """
    basis: List[GuideBasis]
    """Each accepted rule the marking rests on, one entry for each rule, ordered by guide
    id and version and then by the rule's place in its guide. Empty when the scheme
    records no basis. What the marking itself records is the scheme's: see
    `SchemeProvenanceBasisDoc`.
    """
    direct_rules: List[RuleReference] = Field(alias='directRules')
    """Direct rules contributing to the result."""
    computed_rules: List[GuideComputedRule] = Field(alias='computedRules')
    """The computed rules the decided rules activated, and which ones activated each."""
    overridden_rules: List[RuleReference] = Field(alias='overriddenRules')
    """Rules replaced by active overrides."""
    support_ids: List[str] = Field(alias='supportIds')
    """References into the evaluation support catalog."""
    detail: Optional[GuideCompiledDetail] = None
    """Complete evaluation and process breakdown for the full profile."""

class GuideComputedRule(_WireModel):
    """A computed rule a compilation activated, and the rules that activated it."""

    rule: RuleReference
    """The computed rule."""
    activated_by: List[RuleReference] = Field(alias='activatedBy')
    """The decided rules whose conditions activated it."""

class GuideContentEvaluation(_WireModel):
    """Complete evidence and compilation result for document guide evaluation."""

    document_digest: str = Field(alias='documentDigest')
    """Digest of the exact evaluated document bytes."""
    nominations: List[GuideNomination]
    """Canonically ordered lexical nominations."""
    determinations: List[GuideFindingDetermination]
    """The analyst decisions applied. One naming a finding the document no longer holds is
    not listed, so a host prunes by comparing.
    """
    manual_selections: List[ManualGuideSelection] = Field(alias='manualSelections')
    """Validated qualified manual selections."""
    unresolved_finding_ids: List[str] = Field(alias='unresolvedFindingIds')
    """Nomination IDs the author still has to answer: those with no decision whose unit's
    marking does not already cover them. A covered nomination without a decision is in
    none of the accepted, rejected and unresolved lists.
    """
    accepted_finding_ids: List[str] = Field(alias='acceptedFindingIds')
    """Accepted nomination IDs."""
    rejected_finding_ids: List[str] = Field(alias='rejectedFindingIds')
    """Rejected nomination IDs."""
    support_catalog: List[AssertionSupport] = Field(alias='supportCatalog')
    """De-duplicated assertion support graph."""
    units: List[GuideUnitEvaluation]
    """Compilation results for the document and authored parts."""
    limitations: List[AssessmentLimitation]
    """Guide-dimension limitations."""

class GuideDecisionRecord(_WireModel):
    """What a decision on a guide finding was, as the runtime keeps it."""

    decision_digest: str = Field(alias='decisionDigest')
    """Digest of the decision and what it was decided about: `findingId`, `decision`,
    `proposalOrigin`, `guide`, `rule`, `ruleName`, `reference`, `passageText`,
    `passageTruncated`, `evidence`, `documentDate` and `documentDigest`. It does not
    cover the time, the person, the person's `reason` or the `result`.

    It is not unique per record. The same decision confirmed again, or by another
    person, has the same digest. A record is told apart by who decided and when.
    """
    decided_at: str = Field(alias='decidedAt')
    """When the runtime answered, as an ISO 8601 timestamp."""
    actor: GuideActor
    """The person who decided, as the host identified them. The runtime does not verify it;
    its own audit entry for the decision also binds the authenticated caller.
    """
    finding_id: str = Field(alias='findingId')
    """The finding decided on."""
    decision: Union[Literal['accepted', 'rejected'], str]
    """The decision."""
    reason: Optional[str] = None
    """The analyst's note, when one was given."""
    proposal_origin: Optional[Union[Literal['analyst-authored', 'agent-drafted', 'host-imported'], str]] = Field(default=None, alias='proposalOrigin')
    """How the decision proposal was drafted, when the host said."""
    guide: GuideSummary
    """The guide the rule belongs to."""
    rule: RuleReference
    """The rule decided on."""
    rule_name: str = Field(alias='ruleName')
    """The rule's name."""
    reference: Optional[str] = None
    """The rule's reference in its guide, such as an item number."""
    passage_text: str = Field(alias='passageText')
    """The passage the finding was found in, cut on a character boundary at 8 KiB: 8192
    bytes of UTF-8.
    """
    passage_truncated: StrictBool = Field(alias='passageTruncated')
    """True when `passageText` was cut."""
    evidence: List[ContentEvidenceSpan]
    """The evidence the rule matched, with the matched text."""
    document_date: Optional[str] = Field(default=None, alias='documentDate')
    """The document's date, when the request gave one: a real calendar date, as YYYY-MM-DD.
    """
    document_digest: str = Field(alias='documentDigest')
    """SHA-256 digest of the exact accepted UTF-8 document bytes."""
    result: Optional[GuideDecisionResult]
    """The whole marking the decision led to. Null when nothing was decided into one."""

class GuideDecisionResult(_WireModel):
    """The whole marking a decision led to."""

    rendered: str
    """The marking's own text, as `GuideCompiledResult.rendered` defines it."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color when the scheme supplies one."""
    assertions: List[AssertionReference]
    """The facts the marking states."""
    surfaces: List[RenderedSurface]
    """The marking's other surfaces that hold facts, as `GuideCompiledResult.surfaces`
    defines them.
    """
    basis: List[GuideBasis]
    """Each basis the marking rests on."""

class GuideDeterminationInput(_WireModel):
    """Set-semantic analyst input supplied to guide evaluation."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    findings: List[GuideFindingDetermination]
    """Decisions for lexical nominations."""
    manual_selections: List[ManualGuideSelectionInput] = Field(alias='manualSelections')
    """Qualified rules manually selected by the analyst."""

class GuideDuration(_WireModel):
    """How long a rule's outcome lasts, as the guide states it. Exactly one member is
    present.
    """

    years: Optional[int] = None
    """Whole years, counted from the date of the document the rule is applied to, never
    from the guide's date.
    """
    until: Optional[str] = None
    """A fixed date, a real calendar date as YYYY-MM-DD."""
    event: Optional[str] = None
    """An event, in the guide's words."""

class GuideFactReference(_WireModel):
    """Joins assertion support to the guide fact that supplied its authority."""

    kind: Union[Literal['accepted-finding', 'manual-selection', 'projected-finding'], str]
    """Authority state of the referenced guide fact."""
    fact_id: str = Field(alias='factId')
    """Finding or manual-selection identifier."""

class GuideFindingDetermination(_ClosedOnConstruction):
    """Records an explicit analyst decision about one lexical nomination."""

    finding_id: str = Field(alias='findingId')
    """The nominated occurrence decided on. Its identifier is the content address of the
    rule and the passage it was found in. It depends on the rule and the passage's words
    only, so it stays the same while that passage reads the same, wherever it moves, and
    a decision carries across revisions of the scheme and the composition. Identical
    passages of one rule are told apart by their order in the document. It changes, and
    the finding is asked about again, when the rule itself or the passage's words
    change. Markings in the passage do not count. The audit ignores a determination
    naming a finding the document does not hold; the decision route refuses a decision
    on one with `unknown-finding`.
    """
    decision: Annotated[Union[Literal['accepted', 'rejected'], str], _KnownOnConstruction]
    """Analyst decision for the nominated occurrence."""
    reason: Optional[str] = None
    """Optional note from the analyst on the decision. It may run to several lines. The
    runtime refuses a reason that contains a control character other than a line break
    or a tab, with 400 `INVALID_INPUT` and `detail.reason` set to `invalid-reason`. It
    sets no limit on its length beyond the deployment's request body limit.
    """
    proposal_origin: Optional[Annotated[Union[Literal['analyst-authored', 'agent-drafted', 'host-imported'], str], _KnownOnConstruction]] = Field(default=None, alias='proposalOrigin')
    """Optional provenance for how the decision proposal was drafted."""

class GuideNomination(_WireModel):
    """Evidence-preserving lexical nomination requiring analyst review."""

    finding_id: str = Field(alias='findingId')
    """Deterministic identity of this finding: the content address of the rule and the
    passage it was found in. It depends on the rule and the passage's words only, so it
    stays the same while that passage reads the same, wherever it moves, and a decision
    carries across revisions of the scheme and the composition. Identical passages of
    one rule are told apart by their order in the document. It changes, and the finding
    is asked about again, when the rule itself or the passage's words change. Markings
    in the passage do not count.
    """
    origin: Literal['lexical']
    """Nomination source; lexical evidence is never authoritative itself.

    Always `lexical`, and fixed for this major version. A nomination is by definition a
    rule's evidence matched in the document text, and the counts, determinations and
    advisory results that refer to nominations all mean lexical ones. A proposal from
    any other source (an analyst, an agent, a host) reaches the analyst as a manual
    selection with its own `proposalOrigin`. A new nomination source would change what
    this list means, so it would arrive as a new field, not as a new value here.
    """
    rule: RuleReference
    """Qualified rule nominated by the evidence."""
    rule_name: str = Field(alias='ruleName')
    """The rule's name."""
    reference: Optional[str] = None
    """The rule's reference in its guide, such as an item number."""
    description: Optional[str] = None
    """The rule's text, as written."""
    rationale: Optional[str] = None
    """The rule's remarks, as written."""
    duration: Optional[GuideDuration] = None
    """How long the rule's outcome lasts, as the guide states it."""
    passage: DocumentPassage
    """The passage the evidence was found in: what the author is asked about."""
    evidence: List[ContentEvidenceSpan]
    """Evidence occurrences supporting the nomination."""
    proposed_assertions: List[AssertionReference] = Field(alias='proposedAssertions')
    """Assertions the rule would propose if accepted."""
    proposed_rendered: str = Field(alias='proposedRendered')
    """What the rule's outcome reads as in the scheme, for display. A rule that states a
    marking shows it as stated. Facts the rule names are written as a marking's own text
    is, as `GuideCompiledResult.rendered` describes.
    """
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Color of the proposed marking when the scheme supplies one."""
    unit_id: str = Field(alias='unitId')
    """The id of the unit the finding is about: the part or unmarked span that holds all of
    its evidence, else `document`. A nomination whose evidence spans more than one unit
    belongs to `document`.
    """
    covered: StrictBool
    """Whether the authored marking of the finding's unit already meets what its rule calls
    for there. A covered finding is not a question; accepting it cites the rule.
    """

class GuideRule(_WireModel):
    """A rule in a marking guide as a client sees it: what the rule covers and what it
    contributes to the marking when active.

    `outcome.rendered` or `outcome.concepts` provides the marking contribution. How the
    engine finds the rule in text and when a computed rule activates stay with the
    engine. A scan of supplied text reports which rules it found and the text they
    matched.

    A guide document authors its rules as `GuideRuleDoc` entries in `guide.rules`.
    """

    rule: RuleReference
    """Identity of the rule in the guide or layer that supplied it."""
    reference: Optional[str] = None
    """The rule's own reference in its guide, such as an item number. Shown with the
    guide's name when the rule may apply.
    """
    name: str
    """Human-readable display name."""
    description: Optional[str] = None
    """Description of the data element this rule covers."""
    category: Optional[str] = None
    """Guide category ID for grouping in the UI."""
    outcome: GuideRuleOutcome
    """What this rule contributes when active. At least one of rendered or concepts must be
    set.
    """
    rationale: Optional[str] = None
    """Explanation of why this outcome applies."""
    duration: Optional[GuideDuration] = None
    """How long the rule's outcome lasts, as the guide states it."""
    overrides: Optional[List[RuleReference]] = None
    """Qualified rules whose outcomes this rule replaces when active."""

class GuideRuleLink(_WireModel):
    """A related guide rule with its display name and qualified identity."""

    rule: RuleReference
    """Rule identified in the same guide."""
    name: str
    """Resolved display name."""

class GuideRuleOutcome(_WireModel):
    """The marking or resolved facts a guide rule contributes when active."""

    rendered: Optional[str] = None
    """Marking text supplied by the rule, when the rule states text."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Display color of the marking when the target scheme supplies one."""
    concepts: Optional[List[AssertionReference]] = None
    """Direct facts with their categories resolved in the target scheme."""

class GuideRuleView(_WireModel):
    """Item row rendered by the Guidebook / GuideChecklist (one per rule in a guide)."""

    rule: RuleReference
    """Identity of the rule in the guide or layer that supplied it. A selection pairs its
    ruleId with the enclosing guide's id.
    """
    name: str
    """The rule's display name."""
    reference: Optional[str] = None
    """The rule's own reference in its guide, such as an item number."""
    description: Optional[str] = None
    """The rule's description, when it declares one."""
    outcome_text: str = Field(alias='outcomeText')
    """The rule's outcome for display: its rendered marking, or its concept ids listed in
    order when it has none. Empty when the outcome carries neither.
    """
    is_computed: StrictBool = Field(alias='isComputed')
    """True when the rule has a `when` condition and is activated by it."""
    matcher_labels: List[str] = Field(alias='matcherLabels')
    """Labels the author supplied for the rule's top-level match entries, in declaration
    order. Skip entries with no label. Empty when none have a label.
    """
    depends_on: List[GuideRuleLink] = Field(alias='dependsOn')
    """Rules this compound rule references, in display order."""
    overrides: List[GuideRuleLink]
    """Rules this compound rule overrides when it fires."""
    rationale: Optional[str] = None
    """Optional rationale text from the rule definition."""
    duration: Optional[GuideDuration] = None
    """How long the rule's outcome lasts, as the guide states it."""

class GuideScanResult(_WireModel):
    """A guide rule matched by text scanning, with every span where the rule's keywords or
    matchers fired. Returned by the engine's `scanGuides` and the standalone
    `scanTextForRules` / `scanMultipleGuides` helpers.

    Parallels the scheme-side scan result: one entry per rule hit, with offsets into the
    scanned text.
    """

    category: Optional[str] = None
    """Guide category ID for grouping in the UI."""
    description: Optional[str] = None
    """Description of the data element this rule covers."""
    duration: Optional[GuideDuration] = None
    """How long the rule's outcome lasts, as the guide states it."""
    guide_id: str = Field(alias='guideId')
    """The guide to name in a selection built from this hit. A rule may originate in a
    layer, so the guide id can differ from `rule.artifact.id`.
    """
    matched_keywords: List[str] = Field(alias='matchedKeywords')
    """Matched keywords and author-supplied labels, once each, in first-match order."""
    name: str
    """Human-readable display name."""
    outcome: GuideRuleOutcome
    """What this rule contributes when active. At least one of rendered or concepts must be
    set.
    """
    overrides: Optional[List[RuleReference]] = None
    """Qualified rules whose outcomes this rule replaces when active."""
    rationale: Optional[str] = None
    """Explanation of why this outcome applies."""
    reference: Optional[str] = None
    """The rule's own reference in its guide, such as an item number. Shown with the
    guide's name when the rule may apply.
    """
    rule: RuleReference
    """Identity of the rule in the guide or layer that supplied it."""
    spans: List[GuideScanSpan]
    """Every place in the text where the rule fired, in the order found."""

class GuideScanSpan(_WireModel):
    """One match in the exact document text supplied to a guide scan."""

    label: Optional[str] = None
    """Matched keyword or author-supplied label. Omitted for a match with no display label.
    The span itself identifies the matching source text.
    """
    span: TextSpan
    """Half-open range in UTF-8 bytes of the scanned text."""

class GuideSelection(_WireModel):
    """The rules a caller selected within one guide. A guide may appear once in a request.
    An empty list explicitly evaluates that guide with no selected rules. The same rule
    id in another guide names a different rule.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    guide_id: str = Field(alias='guideId')
    """The guide to evaluate in this Context."""
    rule_ids: List[str] = Field(alias='ruleIds')
    """Selected rule ids local to this guide."""

class GuideStructuralView(_WireModel):
    """Render-ready Guidebook tree for a guide: its rules grouped under the guide's
    categories, with every compound rule in one `_compound` category at the end.
    """

    id: str
    """The guide id."""
    name: str
    """The guide's display name."""
    description: str
    """The guide's description. Empty when the guide declares none."""
    marking: Optional[str] = None
    """The guide document's own overall marking, exactly as its `guide.marking` writes it.
    Display only: never interpreted. Absent when the document declares none.
    """
    categories: List[GuideViewCategory]
    """The guide's categories in declared order, each with its checkable rules, followed by
    the `_compound` category that holds every rule with a `when` condition. A category
    with no rules is left out.
    """
    uncategorized: List[GuideRuleView]
    """Checkable rules that name no category, or a category the guide does not declare.
    """
    vocabulary: Optional[Dict[str, Term]] = None
    """Display-term overrides the guide declares, unresolved."""

class GuideSummary(_WireModel):
    """A guide the audit searched, as a person cites it."""

    kind: Union[Literal['scheme', 'layer', 'guide', 'access', 'crosswalk', 'context'], str]
    """Artifact family."""
    id: str
    """Artifact identifier."""
    version: str
    """Resolved immutable artifact version."""
    digest: Optional[str] = None
    """Content digest when the resolver can supply one."""
    name: str
    """The guide's name."""
    issuer: Optional[str] = None
    """Who issued the guide and owns the decisions in it."""
    issued: Optional[str] = None
    """The date the guide was issued or last reviewed, a real calendar date as YYYY-MM-DD.
    """
    contact: Optional[str] = None
    """Whom to ask about the guide. Shown only: nothing is ever sent to it."""
    vocabulary: Optional[Dict[str, Term]] = None
    """The guide's display words, such as what it calls a rule."""

class GuideTargetResult(_WireModel):
    """Marking contributed by all active guide rules targeting one scheme."""

    scheme: ArtifactReference
    """The exact scheme that combined the contributions."""
    effective_markings: List[str] = Field(alias='effectiveMarkings')
    """Nonempty markings contributed to this scheme by rules that survived overrides.
    Preserve evaluation order and repeated contributions.
    """
    rendered: str
    """The marking rendered by this scheme, possibly empty."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color when the scheme supplies one."""
    explanations: Optional[List[AggregateExplanation]] = None
    """Explanations of this scheme's combined marking. A compiled result carries its
    explanations directly.
    """

class GuideUnitCoverage(_WireModel):
    """Coverage of one unit against determined and projected requirements. Each report
    compares the authored marking with the facts the compiled marking's own output
    writes, as `GuideCompiledResult.rendered` describes, and its `rendered` is that
    compiled marking's own text. A category default the scheme fills is no part of what
    the compiled marking requires. With no authored marking, every other such fact is
    missing, whether or not the compiled marking stands on its own, and the unit is
    covered only when there are none. Either way `missingLabels` are spelled as the
    output writes them, and each fact in `missing` carries the source the compiled
    marking gives it: `guide` for what the guidance states.
    """

    unit_id: str = Field(alias='unitId')
    """Identifier of the evaluated document unit."""
    determined_coverage: Optional[CheckCoverageResult] = Field(alias='determinedCoverage')
    """Coverage against currently accepted/manual facts."""
    projected_coverage: Optional[CheckCoverageResult] = Field(alias='projectedCoverage')
    """Advisory coverage assuming unresolved nominations are accepted."""

class GuideUnitEvaluation(_WireModel):
    """Determined and projected compilation for one document unit."""

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""
    unit_id: str = Field(alias='unitId')
    """Opaque document unit identifier."""
    determined: Optional[GuideCompiledResult]
    """Compilation over accepted findings and manual selections."""
    projected: Optional[GuideCompiledResult]
    """Advisory compilation additionally assuming unresolved nominations."""

class Health(_WireModel):
    """Response body for GET /v1/health"""

    status: Literal['ok']
    """Always `"ok"` while the server is running."""
    engine_version: str = Field(alias='engineVersion')
    """Engine package version exposed to clients."""
    openapi_version: str = Field(alias='openapiVersion')
    """OpenAPI spec version from info.version in openapi.yaml. SDKs compare this against
    their vendored spec.
    """
    abi_version: Literal['v1'] = Field(alias='abiVersion')
    """Version of the wire interface this server speaks, fixed at `v1`. A client can
    compare it against the version it was built for before making calls.
    """

class InputSpan(_WireModel):
    """One span of the input, by offset and text."""

    span: TextSpan
    """UTF-8 byte range in the submitted marking. In a scan use the matched `marking`
    including its wrapper. In an audit use the part's `marking` or the report's combined
    `whole`.
    """
    text: str
    """The text at that span."""

class LabelPresetView(_WireModel):
    """A named shortcut marking, name only: the marking it stands for stays server-side and
    is expanded by `applyPreset`.
    """

    id: str
    """Preset id, which `applyPreset` takes."""
    label: str
    """Display label for the preset."""
    description: Optional[str] = None
    """Longer explanation of when to use the preset."""
    scope: Optional[str] = None
    """Id of the scope the preset belongs to. A preset without one belongs to the scheme's
    `defaultScope`.
    """

class ManualGuideSelection(_WireModel):
    """Validated manual guide fact bound to a document revision."""

    document_digest: str = Field(alias='documentDigest')
    """Digest of the exact document revision reviewed."""
    rule: RuleReference
    """Qualified loaded rule selected by the analyst."""
    evidence: List[ContentEvidenceSpan]
    """Evidence in the submitted document supporting the selection."""
    reason: str
    """Analyst-supplied reason for the selection."""
    proposal_origin: Optional[Union[Literal['analyst-authored', 'agent-drafted', 'host-imported'], str]] = Field(default=None, alias='proposalOrigin')
    """Optional provenance for how the selection proposal was drafted."""
    selection_id: str = Field(alias='selectionId')
    """Deterministic selection identity."""

class ManualGuideSelectionInput(_WireModel):
    """Input for an analyst-selected rule that lexical scanning missed."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    document_digest: str = Field(alias='documentDigest')
    """Digest of the exact document revision reviewed."""
    rule: RuleReference
    """Qualified loaded rule selected by the analyst."""
    evidence: List[ContentEvidenceSpan]
    """Evidence in the submitted document supporting the selection."""
    reason: str
    """Analyst-supplied reason for the selection."""
    proposal_origin: Optional[Literal['analyst-authored', 'agent-drafted', 'host-imported']] = Field(default=None, alias='proposalOrigin')
    """Optional provenance for how the selection proposal was drafted."""

class MarkingDocument(_WireModel):
    """Other markings in the same document. The request's role describes the marking under
    judgment. A scheme without parts refuses these relationships.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    whole: Optional[MarkingInput] = None
    """The containing whole of a part. Supplied assertions take precedence over its text
    because the rendered view may omit facts.

    The whole does two jobs. In a scheme that reads parts with their whole it is the
    reading context for the scheme's whole-aware rules: a rule condition with `target:
    'whole'` is answered from it. And in every scheme, whether or not it reads parts
    with their whole, `process`, `validate` and `explain` compare a part that is valid
    on its own with its whole. That is the comparison a whole is judged by against its
    parts and the one `checkCoverage` gives, asked of this one part: category by
    category, in the direction each category's rollup declares. A category a rollup
    pipeline resolves is judged instead by what rolling the whole up with this part
    would add or drop. A category whose rollup has no direction one part can be judged
    by, such as `first`, is left to the whole.

    What the part carries beyond its whole is one `exceeds-whole` error on the part. Its
    `affectedConcepts` names every finding: first what the whole does not cover, then
    what the whole carries that the part does not allow. Its `categoryId` is set when
    every finding is in one category. It offers no fix, because whether the part or the
    whole should change is the author's call. A part that breaks its own rules reports
    those errors and is not compared. Its own rules are the scheme's: an in-process
    engine's `afterValidate` plugin runs after the comparison and does not change
    whether it happens. A call's `document.parts` and a document scan or audit read each
    part in the whole without this comparison; they judge coverage on the whole instead.

    A part is compared with its whole as the engine settles the whole: read, modernized,
    completed by what the scheme's rules imply and judged, the same settling `valid`
    reports for the whole on its own. A whole spelled with a retired concept is compared
    as its replacement, and a fact the whole's rules add is one the part is compared
    with.

    The same holds wherever a part meets its whole: here; for each of a call's
    `document.parts`, however the call's whole came, as text or as facts; and for each
    input `SchemeEngineAdapter.aggregate` reads against a whole. A part that takes a
    value from its whole, such as a list it stands for, takes it from that settled
    whole.

    What the part gets depends on the state of its whole:

    - A whole that reads and is valid is verified. The part's rules read it, and
      `process`, `validate` and `explain` compare the part with it.
    - A whole that reads but is invalid, or does not read, is not verified. The part is
      still read and judged by its own rules but is not compared with the whole, so it
      never carries `exceeds-whole`. It always carries the `whole-unverified` notice.
    - With no whole given, the part is judged by its own rules alone. It carries the
      `whole-unverified` notice only when one of its rules was left unresolved.

    Without a verified whole, what needs the whole is left open instead of guessed: a
    rule condition with `target: 'whole'` is unresolved, so its rule never fires, as
    `RuleConditionTarget` describes. A stand-in is the exception, because it is
    shorthand for the whole's values and means nothing without them: a part that leaves
    a category to a concept that declares `stands_for_whole` carries a
    `stand-in-requires-whole` error naming it.
    """
    parts: Optional[List[str]] = None
    """Parts to read and compare against the whole being judged. An empty array requests
    document judgment with no parts. Omit the field to judge a standalone whole.
    """

class MarkingInput(_WireModel):
    """One marking supplied as text, assertions or both. Supply at least one source. Each
    operation specifies whether its text and facts may coexist. A containing whole uses
    the assertions as its complete state whenever supplied, even when the text shows
    just one scope.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    marking: Optional[str] = None
    """Text of the marking as written."""
    assertions: Optional[List[Assertion]] = None
    """Facts of the marking, with their values and provenance."""

class MarkingValidation(_WireModel):
    """How an audit judged one authored marking, whole or part.

    `valid` and `inputWasValid` mean exactly what `ValidateResult` defines them to mean.
    An audit asks whether the marking was right as the author wrote it, and that is
    `inputWasValid`; `valid` says whether it stands once the engine has settled it, as
    it does everywhere else.

    It carries the marking's facts and how far recognition got with it, so a caller that
    rolls markings up, checks access or offers a correction works from the audit instead
    of reading each marking a second time.
    """

    assertions: List[Assertion]
    """The facts the marking states, settled and listed in print order as a validate
    result's `assertions` are, in the role the marking has in this document.
    """
    recognition: RecognitionResult
    """UTF-8 byte positions within `DocumentPartAssessment.marking` including its wrapper,
    or within `DocumentAuditReport.whole` for a whole. The combined whole may join
    separate surfaces at different document positions.
    """
    valid: StrictBool
    """Whether the marking stands once settled, as `ValidateResult.valid`."""
    input_was_valid: StrictBool = Field(alias='inputWasValid')
    """Whether the marking needed no change as written, as `ValidateResult.inputWasValid`.
    """
    errors: List[ValidationError]
    """What the scheme's rules find wrong with the settled marking."""
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """The proven fixes for the marking's errors, each clearing the errors it names by id
    in this judgment's `errors`, as in `ProcessResult.proposedFixes`.
    """
    applied_fixes: List[Change] = Field(alias='appliedFixes')
    """Every change the engine made while settling the marking, as
    `ValidateResult.appliedFixes`. Empty when it made none, so a false `inputWasValid`
    is always explained here or in `errors`.
    """
    rendered: str
    """The settled marking, written as validate writes it when the request names no output:
    in the scheme's default format, or for a scheme that declares `render.surfaces`, in
    the defaults for the role the marking has in this document that the rule
    `RenderConfigDoc.surfaces` states for an unnamed output selects.
    """
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Portable scheme-derived display color for the settled marking. Embedding hosts may
    override this presentation default.
    """

class Notice(_WireModel):
    """A notice that applies to this marking. The scheme declares it on a concept.
    Processing, validation, aggregation and `collectNotices` return the notices that
    apply to the settled assertions. Show the full text of each required notice before
    accepting the marking.
    """

    concept_id: str = Field(alias='conceptId')
    """The concept the notice is attached to."""
    concept_name: str = Field(alias='conceptName')
    """The concept's display name, for showing beside the notice."""
    type: Union[Literal['warning', 'admonition'], str]
    """What kind of notice this is."""
    text: str
    """The notice text the marking requires."""
    required: StrictBool
    """Whether the notice must be shown. A host surfaces a required notice before the
    marking is accepted.
    """
    views: Optional[Dict[str, str]] = None
    """Registered notice types by view. For structured output, use the value registered for
    the selected view. Absent when the notice has no registration.
    """

class PresetSuggestion(_WireModel):
    """A shortcut the caller applies by passing `presetId` to `applyPreset`."""

    kind: Literal['preset']
    """A named label preset."""
    preset_id: str = Field(alias='presetId')
    """The id assigned by the scheme."""
    label: str
    """The preset marking as displayed in the picker."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color of the preset marking, when available."""
    name: str
    """Human-readable preset name."""
    description: str
    """Supplementary text for the picker."""
    group: str
    """Display label of the group in which the shortcut appears."""

class ProcessResult(_WireModel):
    """What process answers: everything validate answers, plus what an author needs to
    correct and finish the marking.

    Process is the author's call. A composer, a picker or an editor that helps someone
    write a marking calls it, often on every keystroke, and can send what was typed
    together with the facts already chosen. Beside the validate answer it carries:

    - the corrections that turn the text into canonical text, inside `recognition`;
    - what was read before repair, when repair changed it;
    - the fix paths, each a whole marking the engine has proven to clear the errors it
      names;
    - the outputs the request named in `outputs`, and only those;
    - the options for the categories the request named in `suggestFor`, only when it
      named some.

    The step-by-step trace of how the engine got here is not part of it. That is what
    explain answers, from the same request.
    """

    applied_fixes: List[Change] = Field(alias='appliedFixes')
    """Every change the engine actually made while settling the marking: a departure from
    canonical spelling or order that recognition read through, a repair, a fact a rule
    required, a handed-in fact settling removed, or text read in the other role from the
    one the request names. A removed fact is named with the reason it was removed,
    including a fact handed in with a derived source label that the run does not derive
    again. A requirement that conflicts with an existing concept is not added and
    appears in errors and proposed fixes, with no applied change. Repair never removes
    an author-stated concept. These are the reasons a marking can be `valid` while
    `inputWasValid` is false.

    A departure from spelling or order is reported here without a position. On a process
    result, `recognition.corrections` reports the same departure with the span of the
    text it covers. They are one change seen two ways, so a display shows one of them,
    not both. The role departure, `recognition-role`, is about the whole text: it has no
    span and no entry in `recognition.corrections`, so it is reported only here, and a
    display that shows corrections in place of this list still shows it.
    """
    assertions: List[Assertion]
    """The facts the marking states, as the engine settled them.

    Listed in print order: the order the rendered marking places each concept; a concept
    the rendering leaves out appears where it would print. A concept the rendering has
    no place for at all follows the others of its category, or comes last when its
    category has none, in the order the scheme declares.
    """
    assessment: RenderAssessment
    """The assessment of `rendered`: what it wrote of these facts, what it left out, what
    collapsed into an equivalent, and what it could not write at all. When `rendered`
    carries more than one surface, this is the combined assessment `RenderResult`
    describes. Read it before treating `rendered` as a transport.
    """
    condition_results: Optional[List[ConditionResult]] = Field(default=None, alias='conditionResults')
    """One result per requested name in request order, including repeated names."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Portable scheme-derived display color for the settled marking. Embedding hosts may
    override this presentation default.
    """
    errors: List[ValidationError]
    """What the scheme's rules find wrong with the settled marking. Any entry makes `valid`
    false.
    """
    explanations: Optional[List[AggregateExplanation]] = None
    """How `document.parts` combined for comparison with the whole. Omitted when the engine
    made no rollup decisions for those parts.
    """
    input_was_valid: StrictBool = Field(alias='inputWasValid')
    """True when the text or facts as given needed no change to stand.

    Defined here once, and judged after the same settling as `valid`. A marking can be
    `valid` without having been valid as given: the engine settled it into one that
    stands. A result whose `inputWasValid` is false always says why: each change the
    engine made is in `appliedFixes`, and whatever it could not settle is in `errors`.

    Right as written is judged against the view the text was read as, the one
    `recognition.inputFormat` reports, or for text read on more than one surface, the
    view each surface's part was read as. A fact settling adds, including a restored
    tier parent, counts against it only when that view writes the fact. A view that
    leaves the fact out writes the same text with the fact as without it, so the text
    was right already. Text read as no single view counts the fact when any view that
    read it writes it. Facts handed in with no text are judged against what a request
    that names no output writes them in, by the rule `rendered` follows.

    Text is also not right as written when the request names a role and recognition
    decided the text is a view of the other role, as `recognition.role` reports. The
    result carries that departure in `appliedFixes` under `recognition-role`, and
    `valid` is judged as it would be without it. A request that names its input format
    has said which view the text is: the text is judged as that view, and no role
    departure is raised. On a scan region and on a marking a document audit judges, the
    role the marking's place gives it stands for the request's role: a region found
    inside a wrapper is a part, and an audit judges each marking in the role it has in
    the document.
    """
    notices: List[Notice]
    """The notices the scheme attaches to the concepts in `assertions`, collected the same
    way `SchemeEngine.collectNotices()` collects them. Always present, empty when the
    marking carries none, so a consumer can read the field without checking that it
    exists.
    """
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """The proven fixes for the resulting value's errors, computed from that value after
    applied changes. Each is a whole marking the engine has read back before offering
    it, clears the errors it names in `resolves`, and brings no error the value did not
    already have. Fixes that make the value valid come first. Empty when the marking is
    valid, or when no change the engine could prove clears an error.

    A request's `document.parts` go back in with each fix, as the caller will send them,
    so they are read again in the fix's whole and the fix is judged with them: every
    part that read as a valid part marking in the call still does, and the fix covers
    every part that does. A part that did not read as a valid part marking in the call
    is one no fix to the whole can mend, so it does not keep a fix from being offered,
    and it may still fail beside the fix.

    Proofs spend the call's work budget like the rest of the call. A call that reaches
    the deployment's work ceiling while proving is refused with `WORK_LIMIT`, never
    answered with a shorter list.
    """
    recognition: Optional[RecognitionWithCorrections] = None
    """What recognition made of the text, with the corrections that turn it into canonical
    text. Present exactly when there was text to recognize.
    """
    rendered: str
    """The settled marking, in one string.

    It is written in the output the request names, and in that output alone. With none
    named, a scheme without `render.surfaces` writes its default format, and a scheme
    with them writes each surface the result writes in its default for the marking's
    role, by the rule `RenderConfigDoc.surfaces` states. Every operation that returns
    this shape follows that one rule.

    For a scheme that declares `render.surfaces`, the string holds the outputs
    `RenderConfigDoc.surfaces` selects, in declared surface order and joined by
    `render.surface_separator`: the one output a request names, or with none named the
    one default that writes every other surface's scope beside its own, else each
    surface's default. An output that writes nothing adds nothing, and outputs written
    as XML attributes in one namespace merge into one attribute list. One refused output
    refuses the whole string, and `assessment` says which one and why.
    """
    renders: Dict[str, RenderResult]
    """The outputs the request named in `outputs`, one entry each, keyed by output address.
    Empty when the request named none.

    A host that binds one marking to fields written in different outputs names those
    outputs and gets every one from a single call. An output that could not write the
    state is present and says so in its assessment, because an output that refused to
    write a state is a different fact from one nobody asked for.
    """
    suggestions_for: Optional[Dict[str, SuggestResult]] = Field(default=None, alias='suggestionsFor')
    """The options for each category the request named in `suggestFor`, answered against
    these settled facts exactly as `suggestForCategories` answers them, in the request's
    output format and scope.

    Computed only when asked. Present when the request named `suggestFor`, with one
    entry per category named; absent otherwise. It is how a composer keystroke gets the
    reading and the next picker's options in one round trip instead of two.
    """
    valid: StrictBool
    """True when the marking stands once the engine has settled it: read, repaired,
    completed by what the scheme's rules imply, and judged with no error left.

    Defined here once, and every result that reports `valid` means this, whichever
    operation produced it and whichever door it came through. Reading is tolerant on
    purpose, so the engine settles what it can. Whether the text was right as written is
    what `inputWasValid` and `appliedFixes` answer; no request asks the engine to settle
    less, so validate and process give the same `valid` for the same input, role, scope
    and document.
    """
    warnings: List[Warning]
    """Advisories that do not affect `valid`, such as a deprecated concept."""

class Readiness(_WireModel):
    """Response body for GET /v1/ready"""

    status: Union[Literal['ready', 'starting'], str]
    """Replica readiness state; see `ReadyStatus`."""
    warnings: Optional[List[Union[Literal['audit-degraded', 'application-allowance-exceeded', 'generation-refused', 'desired-state-stale', 'content-refused'], str]]] = None
    """Degraded conditions an operator should act on, in a stable order. Absent when there
    are none. A warning never changes `status`: a ready replica that carries one stays
    ready. Present only for an authenticated caller.
    """

class RecognitionCorrection(_WireModel):
    """One span recognition rewrote, with what it was and what it became."""

    span: TextSpan
    """UTF-8 byte range in the submitted marking. In a scan use the matched `marking`
    including its wrapper. In an audit use the part's `marking` or the report's combined
    `whole`.
    """
    original: str
    """The text as supplied."""
    replacement: str
    """The canonical text it was read as."""
    reason: Union[Literal['case', 'alias', 'order', 'separator'], str]
    """What kind of departure from canonical this was."""

class RecognitionResult(_WireModel):
    """What recognition made of an input string: how far it got, what it read, and what it
    could not account for.

    Every character of the marking region is accounted for: `complete` means recognized
    content, declared syntax, or permitted whitespace, with nothing left over. Finding
    one field is never enough to stop reading. An input that supports two distinct
    readings is `ambiguous` rather than read as either, because picking one by
    declaration order, category order, rank, or assertion count is how a guess becomes a
    confident answer.

    This is what a reader needs and what validate returns. Process returns
    `RecognitionWithCorrections`, which adds how to correct the text.
    """

    status: Union[Literal['complete', 'partial', 'ambiguous', 'unrecognized', 'resource-limit'], str]
    """How far recognition got."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """What the text was read as, when that is decided.

    For a scheme without `render.surfaces`, the format recognized, when exactly one was.
    For a scheme with them, the output address, `surface/view`, of the view the text was
    read as, decided as `RenderConfigDoc.surfaces` states: the same key that view's
    output has in `renders`. The form it happened to be read in is not reported. Absent
    when no one view is decided, as for text that carries the categories of more than
    one surface.
    """
    role: Optional[Union[Literal['whole', 'part'], str]] = None
    """Whether the text is spelled as a whole or a part marking: the role of the view it
    was read as, or, when no one view is decided, the role `RenderConfigDoc.surfaces`
    decides for it.

    Present only for a scheme that declares `render.surfaces`, and only when that role
    is decided, as `RenderConfigDoc.surfaces` states. A request that names no output and
    gives no role is written in its surfaces' defaults for this role. A role the request
    gives, or the place a document gives the marking, decides the role it is judged and
    written in.
    """
    scope: Optional[str] = None
    """Scheme scope the caller requested, or the one the recognized input identifies.
    Absent when neither supplies a unique scope.
    """
    unmatched: List[InputSpan]
    """Input not accounted for as content, syntax, or permitted whitespace."""

class RecognitionWithCorrections(_WireModel):
    """What recognition made of an input string, with the corrections that turn it into
    canonical text.

    The corrections are the edit script recognition read through: each names a span of
    the input, what it said, and the canonical text it was read as. An author's editor
    uses them to show what changed and where. A reader has no use for them, which is why
    only process returns this form.
    """

    status: Union[Literal['complete', 'partial', 'ambiguous', 'unrecognized', 'resource-limit'], str]
    """How far recognition got."""
    input_format: Optional[str] = Field(default=None, alias='inputFormat')
    """What the text was read as, when that is decided.

    For a scheme without `render.surfaces`, the format recognized, when exactly one was.
    For a scheme with them, the output address, `surface/view`, of the view the text was
    read as, decided as `RenderConfigDoc.surfaces` states: the same key that view's
    output has in `renders`. The form it happened to be read in is not reported. Absent
    when no one view is decided, as for text that carries the categories of more than
    one surface.
    """
    role: Optional[Union[Literal['whole', 'part'], str]] = None
    """Whether the text is spelled as a whole or a part marking: the role of the view it
    was read as, or, when no one view is decided, the role `RenderConfigDoc.surfaces`
    decides for it.

    Present only for a scheme that declares `render.surfaces`, and only when that role
    is decided, as `RenderConfigDoc.surfaces` states. A request that names no output and
    gives no role is written in its surfaces' defaults for this role. A role the request
    gives, or the place a document gives the marking, decides the role it is judged and
    written in.
    """
    scope: Optional[str] = None
    """Scheme scope the caller requested, or the one the recognized input identifies.
    Absent when neither supplies a unique scope.
    """
    unmatched: List[InputSpan]
    """Input not accounted for as content, syntax, or permitted whitespace."""
    corrections: List[RecognitionCorrection]
    """Departures from canonical that recognition read through."""

class ReferenceSurfaceLabel(_WireModel):
    """Singular and plural labels for a Handbook, Guidebook or Access Handbook. The engine
    supplies defaults for terms the artifact leaves unspecified.
    """

    singular: str
    """The noun for one, such as `Handbook`."""
    plural: str
    """The noun for more than one, such as `Handbooks`."""

class RenderAssessment(_WireModel):
    """What a render did to the state it was given, bound to that state and that format.

    Answered against the state actually rendered: what was emitted, what was left out,
    what collapsed into an equivalent, and what could not be written at all.

    A caller that needs full-state preservation reads this. A caller that wants a human
    projection can ignore it and still get a useful string.
    """

    emitted: List[AssertionReference]
    """Facts this render wrote."""
    omitted: List[AssertionReference]
    """Facts this render did not write.

    Some of them come back when the written text is read in the same context, because
    the scheme derives them from what was written: a fact a rule adds, a category's
    default, a value a part takes from its whole. The rest are lost to the string, such
    as a fact of a scope or a surface this render does not write, or one a field that
    writes only its own view's spellings has no spelling for (`view_only`). Either way
    the string is a projection of the facts, and a `'full'` render refuses any omission.
    """
    collapsed: List[List[AssertionReference]]
    """Facts written as one, in lists: a concept with a broader one its text already
    implies, or a group with the members only its expansion added. A member the author
    stated is written, so it is not listed here.
    """
    conflicts: List[RenderFieldConflict]
    """Fields that two assertions both claim."""
    unrepresentable: List[UnrepresentableValue]
    """Facts that cannot be written in this format at all, and outputs refused whole."""

class RenderFieldConflict(_WireModel):
    """Two fields of one format that both claim the same assertion."""

    field: str
    """The field, by `name` or category id."""
    assertions: List[AssertionReference]
    """The assertions in conflict."""

class RenderResult(_WireModel):
    """The output of a render: the string, and what producing it did to the state.

    The assessment travels with the string so that a convenience caller cannot
    accidentally treat a lossy projection as a transport. It is bound to this render of
    this state, not to the format in the abstract.

    For a scheme that declares `render.surfaces`, one result can be composed from the
    outputs of every surface it writes, and this is what such a composed result holds.
    The string is composed exactly as `ProcessResult.rendered` is. The assessment
    combines the surfaces written: it lists a fact as omitted only when no written
    surface wrote it, and an unrepresentable or conflicting claim from any surface
    stands. Such a claim is never cancelled because another surface wrote something.
    """

    rendered: str
    """The rendered marking."""
    assessment: RenderAssessment
    """What this render did to the state it was given."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Portable scheme-derived display color for the settled marking. Embedding hosts may
    override this presentation default.
    """

class RenderedSurface(_WireModel):
    """One surface of a marking other than its default, with the facts it holds."""

    scope: str
    """Scheme scope this surface writes."""
    label: str
    """The surface's display label."""
    rendered: str
    """The surface rendered in its default view."""
    display_color: Optional[ConceptColor] = Field(default=None, alias='displayColor')
    """Resolved color when the scheme supplies one."""
    valid: StrictBool
    """Whether the surface stands once settled: no entry of `errors` is an error, as
    `ValidateResult.valid` defines it. A surface that writes a category the scheme's
    `provenance.duration` records into is not valid while a duration limitation of the
    audit stands.
    """
    errors: List[ValidationError]
    """The errors about what the surface writes, chosen as `GuideCompiledResult.errors`
    describes, and, for each duration limitation that stands against a category it
    writes, an error with `kind` `duration-not-recorded` whose message is the
    limitation's reason.
    """

class RuleReference(_WireModel):
    """Identifies the exact resolved semantics of one policy rule."""

    artifact: ArtifactReference
    """Artifact that owns the rule."""
    rule_id: str = Field(alias='ruleId')
    """Rule identifier within the owning artifact."""
    rule_digest: str = Field(alias='ruleDigest')
    """RFC 8785/SHA-256 digest of the canonical resolved rule content."""

class ScanDocumentMarkings(_WireModel):
    """The markings a document carries outside the text a scan reads.

    A host that scans one field of a form holds the rest of the document elsewhere: the
    whole in a header field, parts in sibling fields. A scheme's part requirement can
    depend on them, so the scan is told about them. They decide only whether a part
    marking is required. They are not scanned, and no entry of `results` or `unread`
    comes from them.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    whole: Optional[MarkingInput] = None
    """The whole outside the scanned text. When judging whether parts are required,
    supplied assertions take precedence over a scoped rendering. Omit when the document
    has no whole outside this text.
    """
    parts: Optional[List[str]] = None
    """Part markings the document holds outside the scanned text, such as those in other
    fields. Each entry is a marking in one of the scheme's part formats, or any format
    the scheme reads. Empty or absent, the document holds no part outside the scanned
    text.
    """

class ScanLimits(_WireModel):
    """How far a scan got, and what stopped it.

    A scan spends one work budget over a whole document: finding the regions a marking
    could occupy costs against it, and so does reading each one. A document large enough
    exhausts it, and then the answer is a shorter list of markings than the document
    holds, and a shorter list is indistinguishable from a clean one unless the scanner
    says so. For a scanner whose answer decides how a document is handled, that is the
    difference between "this document carries no marking" and "this document was not
    read to the end", so it is reported rather than inferred.

    `complete` means the whole document was offered to recognition. `resource-limit`
    means the budget was spent or the caller aborted, and `limitHit` names which.
    `regionsFound` is how many candidate regions the scan considered, which is the
    number that makes a zero result legible.
    """

    status: Union[Literal['complete', 'resource-limit'], str]
    """Whether the document was read to the end, and if not, why not."""
    limit_hit: Optional[Union[Literal['input-length', 'transitions', 'lookups', 'live-states', 'sweep'], str]] = Field(default=None, alias='limitHit')
    """The ceiling that stopped the scan, when one did."""
    regions_found: int = Field(alias='regionsFound')
    """Candidate regions the scan considered."""

class ScanOutcome(_WireModel):
    """What `scan` returns: the markings it found, the wrapped marks it could not read, and
    how far it got.

    An empty list is what a clean document and an abandoned one both look like, so the
    limit report travels beside the markings on every scan instead of behind a second
    call. A caller whose next step depends on completeness reads `limits`; one that only
    highlights matches reads `results`. A caller that shows the author what is wrong
    with the document reads `unread` and `unmarked` too.
    """

    results: List[ScanResult]
    """The markings the scan found, in document order."""
    unread: List[UnreadMark]
    """Failed part marking reads with recognition evidence, in document order. Delimiters
    alone do not qualify. Text beyond a stopped scan is absent.
    """
    unmarked: List[TextSpan]
    """The spans of the text that no part marking governs, in document order, listed only
    where the scheme requires a part marking for the document the text and
    `ScanOptions.document` form together. Empty when the scheme has no parts, requires
    none, or its requirement does not hold for that document. Text beyond a stopped scan
    is absent: when `limits.status` is `resource-limit`, the spans cover only the text
    the scan read.
    """
    limits: ScanLimits
    """How far the scan got, and what stopped it."""

class ScanResult(_WireModel):
    """A single marking found during a scheme scan of free text.

    One entry of `ScanOutcome.results` per detected marking occurrence in the document.
    The span addresses the original scan text in UTF-8 bytes. `validation` carries what
    validate answers for the marking, so its facts and validity are available without a
    second call. `wrapped` is `true` when the marking was found inside an
    `embeddedMarkingStyle` wrapper pattern (e.g., a marking in parentheses).
    """

    default_output_format: str = Field(alias='defaultOutputFormat')
    """The output this marking is written in when the scan names no output format:
    `validation.rendered` is written in it.

    Without `render.surfaces`, the format id that read it, or when no single format read
    it, the scheme's default output, the `defaultOutputFormat` its metadata reports.
    With them, the view it was read as, the address `validation.recognition.inputFormat`
    reports, when the form it was read in is one that view writes: its `format` or a
    case's format. A marking read in one form that carries more than one surface, such
    as an attribute list, is read as no one view; when the views that name that form all
    write it under one view id, it is written in them, and the default is that bare view
    id, the output format that writes each surface in its view by that id. Any other
    marking, one read in a form its view is only read in or read as no one view, is
    written in the default for its `role`, the `defaultWholeOutputFormat` or
    `defaultPartOutputFormat` its metadata reports, as appropriate.
    """
    inner: Optional[str] = None
    """The marking text inside the wrapper: the capture group of the scheme's
    `embeddedMarking` pattern. Present only when `wrapped` is true. Consumers that need
    to re-process the marking must use this rather than stripping delimiters from
    `marking`, because the wrapper shape is scheme-declared and is not always a pair of
    parentheses.
    """
    marking: str
    """The matched marking string (as found in the document)"""
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """A verified correction to a spelling or a missing separator for this occurrence, when
    available. The original text, validation and offsets still describe the input. For a
    wrapped mark, the replacement applies to its inner text. Each fix refers to error
    ids in this occurrence's validation.errors.
    """
    role: Union[Literal['whole', 'part'], str]
    """Scheme-resolved structural role of this marking: `'whole'` (a document-wide marking:
    a page-top marking, a TLP document tag) or `'part'` (a per-region marking: a
    paragraph mark, a segment, a tag).

    A marking found inside a wrapper is a part, because a scheme that declares a wrapper
    has said that is how a part is written. Otherwise, for a scheme that declares
    `render.surfaces`, it is the role recognition decides for it, the one
    `validation.recognition.role` reports, and for a scheme without them, the role the
    scheme's `roleFormats` give the format it was read in. A marking with neither is a
    whole. Consumers should prefer `role` over `wrapped`, which only reflects wrapper
    syntax and not the scheme's whole/part intent.
    """
    span: TextSpan
    """UTF-8 byte range in the original scan text, including any wrapper."""
    validation: ValidateResult
    """What validate answers for this marking, read where it was found and in the role
    `role` names. All recognition spans are UTF-8 byte ranges within this result's
    `marking`, including any wrapper, even when the reader recognized only `inner`. Add
    `span.start` to locate them in the original scan text.

    A single value occupying the entire input can be reported as an invalid whole when
    it has a verified correction. A line within a longer document needs independent
    evidence of a marking. Automatic discovery distinguishes a part from an ordered list
    label, a match confined to an unrelated surface, or an optional word with no
    evidence of the required opening field.
    """
    wrapped: StrictBool
    """Whether the marking was found inside a wrapper pattern (e.g., parentheses)"""

class SchemeScope(_WireModel):
    """One scope a scheme declares, as the scopes resource lists it."""

    id: str
    """Scope identifier, referenced by `scopes` on concepts and categories."""
    label: str
    """Display label for the scope selector."""

class SchemeStructuralView(_WireModel):
    """Render-ready Handbook tree for a scheme: its concepts grouped under the scheme's
    categories.
    """

    id: str
    """The scheme id."""
    name: str
    """The scheme's display name."""
    description: str
    """The scheme's description. Empty when the scheme declares none."""
    marking: Optional[str] = None
    """The scheme document's own overall marking, exactly as its `scheme.marking` writes
    it. Display only: never interpreted. Absent when the document declares none.
    """
    categories: List[SchemeViewCategory]
    """The scheme's categories in declared order, each with the concepts that belong to it.
    A category with no concepts is left out.
    """
    uncategorized: List[ConceptView]
    """Concepts that belong to none of the scheme's loaded categories. Usually empty."""
    vocabulary: Optional[Dict[str, Term]] = None
    """Display-term overrides the scheme declares, unresolved."""

class SchemeSummary(_WireModel):
    """Context scheme summary response."""

    id: str
    """Scheme identifier from the scheme metadata."""
    version: str
    """Scheme semantic version."""
    name: str
    """Display name from the scheme metadata."""
    description: Optional[str] = None
    """Free-text description from the scheme metadata. Omitted when the scheme has none.
    """
    definition: Optional[str] = None
    """Human-readable definition of the scheme, for tooltips and about panels."""
    guidance: Optional[str] = None
    """Usage guidance for the scheme, shown in reference views."""
    marking: Optional[str] = None
    """The scheme document's own overall marking, exactly as its `scheme.marking` writes
    it. Display only: never interpreted. Omitted when the document declares none.
    """
    color_from: Optional[str] = Field(default=None, alias='colorFrom')
    """Single-category scheme-default color source, when category mode is used."""
    role_aware: Optional[StrictBool] = Field(default=None, alias='roleAware')
    """Whether a part is read with its whole (`part.read_with_whole`). Omitted or false for
    a scheme without parts.
    """
    has_parts: StrictBool = Field(alias='hasParts')
    """Whether the scheme declares parts. False: nothing is read as a part, no part is
    required, and a request that names the part role is refused.
    """
    has_whole_category_requirements: StrictBool = Field(alias='hasWholeCategoryRequirements')
    """True if the scheme declares category requirements for a whole or a document. A
    whole's rendered text may omit facts in another scope.
    """
    vocabulary: Optional[Dict[str, Term]] = None
    """Display vocabulary: the scheme's `vocabulary` terms, followed by `whole` and `part`
    from `whole.called` and `part.called` when stated.
    """
    reference_surface_label: ReferenceSurfaceLabel = Field(alias='referenceSurfaceLabel')
    """Display label for this scheme's own reference component, the Handbook: the scheme's
    override or the generic "Handbook" / "Handbooks" when it declares none. Always
    populated.
    """
    role_formats: Optional[RoleFormats] = Field(default=None, alias='roleFormats')
    """Render format IDs grouped by role. For a scheme without `render.surfaces`,
    `whole.read_in` and `part.read_in`, which the scanner reads a marking's role from.
    For a scheme with them, the scanner takes the role from the view a marking was read
    as, and these lists are derived from the views for a caller that picks a format per
    role: each role lists the forms of the views that state it, `format`, case formats
    and `also_read_in` in that order, surfaces and views in declared order and each
    format once.
    """
    embedded_marking: Optional[List[EmbeddedMarkingStyle]] = Field(default=None, alias='embeddedMarking')
    """Ways a marking may appear embedded in free text. Omitted when the scheme declares
    none, which is how a client tells that inline marking is off.
    """
    default_scope: Optional[str] = Field(default=None, alias='defaultScope')
    """Default scope id applied when a marking asserts no scope explicitly. Present exactly
    when the scheme declares scopes. Pairs with the per-category `scopes` lists on the
    categories sub-resource so a remote adapter can reconstruct which categories a
    scope-only assertion set targets: the metadata the assertion-set aggregate path
    needs to render scoped categories that the whole-marking format would otherwise
    drop.
    """
    scope_label: Optional[str] = Field(default=None, alias='scopeLabel')
    """Display label for the scope selector shown in UIs. Omitted when the scheme declares
    none. Carried here so `getSchemeMeta` answers the same for a remote adapter as it
    does for a local one; without it the selector is labeled from the scheme document in
    one mode and left unlabeled in the other.
    """
    default_output_format: Optional[str] = Field(default=None, alias='defaultOutputFormat')
    """The resolved output when the caller specifies neither a role nor a format."""
    default_part_output_format: Optional[str] = Field(default=None, alias='defaultPartOutputFormat')
    """Resolved default output for a part. Absent if the scheme has no parts. A scheme with
    render surfaces returns a `surface/view` address.
    """
    default_whole_output_format: Optional[str] = Field(default=None, alias='defaultWholeOutputFormat')
    """Resolved default output for a whole. A scheme with render surfaces returns a
    `surface/view` address. `roleFormats` lists readable formats.
    """

class SuggestResult(_WireModel):
    """Choices a picker may offer. Omit the scope to ask about the complete marking. A
    named scope limits the answer to that scope.

    The engine checks establishing requirements on the settled facts before asking about
    replacements. Until every applicable one holds, new choices are limited to their
    members (including alternatives for satisfied groups) and presets that establish the
    marking. A scope with no applicable establishing requirement has no such
    restriction.

    If no establishing choice is available in the underlying picker, ordinary choices
    remain available. The engine decides this before filtering by search text or
    requested categories and before paging. An incomplete answer cannot trigger this
    fallback. Ordinary unmet requirements never withhold a choice. Absence from a
    suggestion list does not remove a fact or pending value. The caller may always
    submit text or assertions.

    How the current marking reads and whether it stands are what validate and process
    answer, and suggest does not repeat them. A caller that wants both in one round trip
    asks process for them with `suggestFor`.
    """

    suggestions: List[Suggestion]
    """The concepts and label presets on offer, in display order."""
    warnings: List[Warning]
    """Advisories raised while building the options, such as a concept source that could
    not answer in full. Empty when there were none. Advisories about the marking itself
    belong to validate and process.
    """

class SuggestionRequirement(_WireModel):
    """A concept the choice would require and the spelling to show for it."""

    concept_id: str = Field(alias='conceptId')
    """Required concept, before the author chooses where to state it."""
    display: str
    """Operational display in the requested marking view."""

class Term(_WireModel):
    """A singular/plural display-word pair."""

    singular: Optional[str] = None
    """The word for one, such as `rule`."""
    plural: Optional[str] = None
    """The word for more than one, such as `rules`."""

class TextSpan(_WireModel):
    """Half-open byte range in the UTF-8 string named by the enclosing field, counted as
    sent without normalization. Offsets must be Unicode scalar boundaries in ascending
    order within the source. Equal offsets denote an empty range.
    """

    start: int
    """Zero-based inclusive byte offset."""
    end: int
    """Zero-based exclusive byte offset."""

class TextValueEncoding(_WireModel):
    """A free-text value stored exactly as supplied."""

    type: Literal['text']
    """Plain text, stored exactly as supplied."""
    max_length: Optional[int] = Field(default=None, alias='maxLength')
    """Reject a value longer than this many characters."""

class TierComposition(_WireModel):
    """How a tiered concept composes inside one field: what attaches a tier level to the
    one above it, and the view each half of the composed token is written in.

    The head is the level being composed with and the child is the level this entry
    governs. They need not agree: a format that spells its concepts out can still want
    the head short inside a composed token, where the composed form is a name in its own
    right. Either falls back to the field's view, and neither reaches a head written on
    its own.
    """

    tier: str
    """The tier label this entry governs."""
    attached_by: str = Field(alias='attachedBy')
    """What attaches this tier level to the one it composes with."""
    view: Optional[str] = None
    """View for the composed token's child; falls back to the field's view."""
    head_view: Optional[str] = Field(default=None, alias='headView')
    """View for the composed token's head; falls back to the field's view."""

class TraceEntry(_WireModel):
    """One step in the engine's explanation trace: which stage acted, what it did, and
    which concept/rule was involved.

    Lives in `ExplanationTrace.entries`. Consumers use the trace to render a "why was
    this marking produced?" breakdown. `stage` is one of `parse | repair | infer |
    validate | render`; `conceptId` and `ruleId` identify the specific element that
    drove the action.
    """

    stage: str
    """The pipeline stage that acted, such as `parse`, `normalize`, `repair`, `infer`,
    `validate`, `render`, `aggregate` or `whole`. The latter records a value a part took
    from its whole. The set is open.
    """
    action: str
    """What the stage did, as a short machine-readable token, such as `asserted`,
    `inferred`, `removed` or `unmatched`. An open string.
    """
    detail: str
    """A sentence describing the step for a person. It is prose and must not be parsed; the
    structured fields carry the ids.
    """
    concept_id: Optional[str] = Field(default=None, alias='conceptId')
    """The concept the step acted on, when it acted on one."""
    concept_name: Optional[str] = Field(default=None, alias='conceptName')
    """Resolved operational display for `conceptId` (the concept's rendered marking view),
    so a "why" breakdown UI can show the marking rather than the raw id. `conceptId`
    stays as the machine key.
    """
    category_id: Optional[str] = Field(default=None, alias='categoryId')
    """Category the action landed in, when the acting rule declared one. This is the
    structured channel for the category: `detail` is human-facing prose and must never
    be parsed to recover it.
    """
    rule_id: Optional[str] = Field(default=None, alias='ruleId')
    """The scheme rule that drove the step, when one did."""
    trigger_concept_ids: Optional[List[str]] = Field(default=None, alias='triggerConceptIds')
    """Concept IDs that triggered the rule producing this entry."""

class TraceInference(_WireModel):
    """Inference recorded in an explanation trace."""

    rule_id: str = Field(alias='ruleId')
    """The id of the inference rule that fired."""
    concept_id: str = Field(alias='conceptId')
    """The concept the rule added."""
    concept_name: Optional[str] = Field(default=None, alias='conceptName')
    """Resolved operational display for `conceptId` (the concept's rendered marking view),
    so a "why" breakdown UI can show the inferred marking rather than the raw id.
    `conceptId` stays as the machine key.
    """
    explanation: str
    """Why the rule added the concept, in words."""

class TraceRepair(_WireModel):
    """Repair recorded in an explanation trace."""

    rule_id: str = Field(alias='ruleId')
    """The id of the repair rule that fired."""
    description: str
    """What the repair does, as the scheme describes it."""
    before: str
    """The text before the repair."""
    after: str
    """The text after the repair."""
    cosmetic: Optional[StrictBool] = None
    """True when the repair changed only formatting and left the assertions as they were.
    """

class TraceValidationIssue(_WireModel):
    """Validation issue recorded in an explanation trace: the constraint that failed and
    its message, and nothing else. The category, severity and concepts of the error it
    came from belong to the error, which a validate or process result reports in
    `errors`.
    """

    kind: str
    """The same open classification as `ValidationError.kind`."""
    rule_id: Optional[str] = Field(default=None, alias='ruleId')
    """The authored rule's id, present only for a rule failure."""
    message: str
    """What is wrong, in words."""

class UnreadMark(_WireModel):
    """A wrapped mark a scan found but could not read.

    The scheme's embedded pattern located this text. The part reader found evidence of
    an attempted marking, such as a partial read or a suggested correction, but the scan
    could not return a marking in `ScanOutcome.results`. A wrapper or its position alone
    supplies no such evidence. The span addresses the original scan text in UTF-8 bytes.
    """

    text: str
    """The wrapped text as found in the document, wrapper included."""
    span: TextSpan
    """UTF-8 byte range in the original scan text, including any wrapper."""
    inner: str
    """The text inside the wrapper: the capture group of the scheme's `embeddedMarking`
    pattern.
    """
    errors: Optional[List[ValidationError]] = None
    """Findings for the inner marking. Omitted when the scan reached a work limit before
    evaluation completed. An empty list is a completed check.
    """
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """Fixes for the inner text. Keep the wrapper when applying a fix. Each fix names ids
    in this mark's `errors`. Empty when `errors` is omitted or no fix was proven.
    """
    leading: StrictBool
    """Whether the mark stands where a part mark goes: at the start of its paragraph. Both
    of these hold for a leading mark.

    Its line starts a paragraph. The line starts at the beginning of the text or just
    after the last line feed before `span.start`. It starts a paragraph when it is the
    first line, when the line before it is blank or ends in `.`, `!`, `?`, `:` or `;`,
    or when the line before it holds only a marking read in the whole role. A line
    following one that opens with a recognized part (optionally after outline labels)
    also starts a paragraph.

    Only whitespace and outline labels come before it on its line: at most three labels,
    each followed by whitespace, in no more than 64 UTF-16 code units after the line's
    leading whitespace. A line feed is not whitespace here. An outline label is one or
    more groups of one to four letters or digits, each closed by `.` or `)` and
    optionally opened by `(` (`1.`, `a)`, `(1)`, `iv.`, `1.a.`, `(a)(1)`); a dotted
    numeral (`1.2`, `1.2.3.`); one bullet (`-`, `*`, `•`, `‣`, `⁃`, `◦`, `▪` or `–`); or
    one to six `#`. So the mark in `(QQ) text`, `1. (QQ) text` and `a) 2. (QQ) text`
    leads, and the one in `See (QQ) text` does not.

    A mark that follows another mark on its line does not lead, whether the earlier mark
    was read or not: in `(S)(QQ)` and in `(S) (QQ)` only `(S)` leads. Wrapped text
    before a mark is a label rather than a mark when its text is one lowercase letter,
    that letter two or three times, one to three digits, or a lowercase roman numeral,
    so the mark in `(a) (QQ) text` leads.
    """

class UnrepresentableFact(_WireModel):
    """A fact this format has no way to write."""

    category_id: str = Field(alias='categoryId')
    """Category containing the asserted concept."""
    concept_id: str = Field(alias='conceptId')
    """Asserted concept identifier."""
    value: Optional[str] = None
    """Captured value for value-bearing concepts."""
    reason: Literal['unframable', 'reserved-literal', 'ambiguous-identity', 'no-field', 'no-view', 'value-lossy']
    """Why this format cannot write it."""
    detail: Optional[str] = None
    """Human-readable detail, for a message rather than a branch."""

class UnrepresentableOutput(_WireModel):
    """An output refused whole. Only a scheme that declares `render.surfaces` refuses one,
    because only its views choose a format by condition, and a choice that cannot be
    made is not a fact some format failed to write.
    """

    output: str
    """The output refused, by its `surface/view` address."""
    reason: Literal['unresolved-context', 'ambiguous-representation']
    """Why it was refused."""
    detail: Optional[str] = None
    """Human-readable detail, for a message rather than a branch."""

class TextInput(_WireModel):
    """Text-input configuration for free-text concepts."""

    placeholder: Optional[str] = None
    """Hint text shown in the empty input."""
    label: Optional[str] = None
    """Label shown with the input."""
    required: Optional[StrictBool] = None
    """Whether a value must be provided. Defaults to true."""
    encoding: Optional[ValueEncoding] = None
    """How the value is spelled and stored. Absent means plain text."""

class AggregateDocument(_WireModel):
    """The rest of the document when the contributors are parts."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    whole: Optional[MarkingInput] = None
    """The containing whole. If assertions accompany its rendered text, the assertions
    supply the complete facts.
    """

class ErrorResource(_WireModel):
    """Resource named by the request, when its identity may be disclosed."""

    kind: str
    """Kind of resource, such as `scheme`, `guide` or `concept`."""
    id: str
    """The identifier or selector the caller supplied."""

class GuideViewCategory(_WireModel):
    """GuideViewCategory wire model."""

    id: str
    """The category id, or `_compound` for the compound rules."""
    label: str
    """The category's display label."""
    items: List[GuideRuleView]
    """The category's rules, in declared order."""

class SchemeViewCategory(_WireModel):
    """SchemeViewCategory wire model."""

    id: str
    """The category id."""
    label: str
    """The category's display label."""
    items: List[ConceptView]
    """The category's concepts, in declared order."""

class RoleFormats(_WireModel):
    """Render format IDs grouped by role. For a scheme without `render.surfaces`,
    `whole.read_in` and `part.read_in`, which the scanner reads a marking's role from.
    For a scheme with them, the scanner takes the role from the view a marking was read
    as, and these lists are derived from the views for a caller that picks a format per
    role: each role lists the forms of the views that state it, `format`, case formats
    and `also_read_in` in that order, surfaces and views in declared order and each
    format once.
    """

    whole: List[str]
    """Format ids a whole marking is read in."""
    part: List[str]
    """Format ids a part marking is read in."""

class ValidationError(_WireModel):
    """One error that makes the marking invalid. Use `kind` to classify it, `id` to relate
    it to fixes and `message` for display.

    A supplied fact with a missing or invalid value is excluded from the settled
    marking. Its error identifies the fact, including the rejected value when supplied.
    Other accepted values of the same concept survive. A part that needs a verified
    whole for a stand-in reports the stand-in in `affectedConcepts`. See
    `MarkingDocument.whole`.
    """

    affected_concepts: Optional[List[AssertionReference]] = Field(default=None, alias='affectedConcepts')
    """Facts involved, qualified by category and value. An `invalid-assertion-value` or
    `missing-assertion-value` error identifies exactly one submitted fact. Its value is
    the exact string supplied, even if empty. Omit the value only when the caller
    omitted it.
    """
    assertion_index: Optional[int] = Field(default=None, alias='assertionIndex')
    """Zero-based position in the request's `assertions` array for a rejected supplied
    value. Counts every submitted entry before filtering or deduplication. Omitted for
    errors in text or a different input.
    """
    category_id: Optional[str] = Field(default=None, alias='categoryId')
    """Category the error concerns. Each missing category in `all_of` has its own error. A
    single error for an `any_of` group omits this field and `affectedConcepts`.
    """
    did_you_mean: Optional[List[AssertionReference]] = Field(default=None, alias='didYouMean')
    """The concepts the unread token was likely meant as. Never empty. `message` gives the
    same hint in words, naming the spellings.

    Set only on an `unmatched-token` error, which is about one token the engine could
    not read, and only when that token reads as a misspelling of some concept's
    spelling. The concepts named are tied for nearest, so their order ranks none above
    another.

    Its absence is no evidence that the token is stray text. A token too short to judge
    carries none, and so does one equally near to too many concepts. A token that
    already spells a concept, apart from case, carries none even when it is also near
    another concept: it was left unread for another reason, such as where it stands, and
    naming a different concept would point the author away from a word they spelled
    right.

    A hint alone cannot authorize an edit. Only proposedFixes supplies verified
    replacements. A missing separator can produce a verified correction without a
    single-concept spelling hint.
    """
    id: str
    """Opaque identifier unique within this report's errors. Deterministic for an identical
    report. Never use it to join separate calls.
    """
    kind: str
    """Classifies the error. A rule failure has kind `rule`. A missing category or an unmet
    group has kind `required-category`. Both carry the authored id in `ruleId`. Other
    kinds include `single-category`, `part-coverage`, `part-excess`, `invalid-part`,
    `exceeds-whole`, `stand-in-requires-whole`, `unmatched-token`, `refused-assertion`,
    `missing-assertion-value` and `invalid-assertion-value`. The set is open. Display
    `message` for an unfamiliar kind.
    """
    message: str
    """What is wrong, in words a person can act on."""
    part_index: Optional[int] = Field(default=None, alias='partIndex')
    """Zero-based position in the supplied parts when the error concerns one part in
    particular. Empty parts retain their positions.
    """
    rule_id: Optional[str] = Field(default=None, alias='ruleId')
    """Id of the authored rule or category requirement. Use `id` to identify this error.
    """

CrosswalkForbidMatch = Annotated[Union[CrosswalkMappingForbidMatch, CrosswalkSelectionForbidMatch], Field(discriminator='kind')]
"""A matched prohibition that aborted a crosswalk translation.

Both branches are named types rather than anonymous object literals because the wire
mirrors this union, and a generated SDK needs a name for each side.
"""


CrosswalkTranslationResult = Annotated[Union[CrosswalkCompletedTranslationResult, CrosswalkForbiddenTranslationResult], Field(discriminator='status')]
"""Result of applying a reviewed directional crosswalk."""


Suggestion = Annotated[Union[ConceptSuggestion, PresetSuggestion], Field(discriminator='kind')]
"""A picker row. Its kind identifies the operation that applies the choice."""


UnrepresentableValue = Annotated[Union[UnrepresentableFact, UnrepresentableOutput], Field(discriminator='reason')]
"""Something a render could not write: one fact, or a whole output. `reason` tells the two
apart, and only a fact carries a `conceptId`.
"""


ValueEncoding = Annotated[Union[TextValueEncoding, CalendarDateValueEncoding, CompositeValueEncoding], Field(discriminator='type')]
"""How a free-text value is spelled and stored: the resolved codec.

A codec, not a validator. Every encoding states both directions, so a value this
contract accepts is a value it can write back.
"""



# Resolve postponed references after every generated declaration exists.
for _model_name in ['Warning', 'ValidateResult', 'AccessDecision', 'AccessRequirementsDescription', 'AccessRuleDescription', 'AccessRuleResult', 'AccessRules', 'AggregateExplanation', 'AggregateResult', 'ArtifactReference', 'Assertion', 'AssertionReference', 'AssertionSupport', 'AssessmentLimitation', 'CalendarDateValueEncoding', 'CategoryView', 'Change', 'CheckCoverageResult', 'CompositeEncodingField', 'CompositeValueEncoding', 'ConceptColor', 'ConceptDescription', 'ConceptModernization', 'ConceptNotice', 'ConceptSuggestion', 'ConceptView', 'ConditionResult', 'ContentEvidenceSpan', 'ContextAccessCheckRequest', 'ContextAccessDecisionResult', 'ContextAccessDescribeRequirementsRequest', 'ContextAccessRequirementsResult', 'ContextComponentDescriptor', 'ContextCrosswalkCandidate', 'ContextCrosswalkDescriptor', 'ContextCrosswalkSelection', 'ContextCrosswalkTranslateRequest', 'ContextCrosswalkTranslationResult', 'ContextDescription', 'ContextDocumentAuditRequest', 'ContextDocumentAuditResult', 'ContextDocumentDecisionRequest', 'ContextDocumentDecisionResult', 'ContextGuideEvaluateRequest', 'ContextGuideEvaluationResult', 'ContextGuideScanRequest', 'ContextGuideScanResult', 'ContextGuideViewResult', 'ContextList', 'ContextResolution', 'ContextSchemeAggregateRequest', 'ContextSchemeAggregateResult', 'ContextSchemeApplyPresetRequest', 'ContextSchemeCheckCoverageRequest', 'ContextSchemeConceptDescriptionResult', 'ContextSchemeCoverageResult', 'ContextSchemeDescriptor', 'ContextSchemeDiffRequest', 'ContextSchemeDiffResult', 'ContextSchemeExplainRequest', 'ContextSchemeExplainResult', 'ContextSchemeNoticesRequest', 'ContextSchemeNoticesResult', 'ContextSchemeProcessRequest', 'ContextSchemeProcessResult', 'ContextSchemeRenderRequest', 'ContextSchemeRenderResult', 'ContextSchemeScanRequest', 'ContextSchemeScanResult', 'ContextSchemeSuggestForCategoriesRequest', 'ContextSchemeSuggestForCategoriesResult', 'ContextSchemeSuggestRequest', 'ContextSchemeSuggestResult', 'ContextSchemeValidateRequest', 'ContextSchemeValidateResult', 'ContextSchemeViewResult', 'ContextVersions', 'CrosswalkCompletedTranslationResult', 'CrosswalkDescription', 'CrosswalkForbiddenTranslationResult', 'CrosswalkMapping', 'CrosswalkMappingForbidMatch', 'CrosswalkOutcome', 'CrosswalkSelectionForbidMatch', 'CrosswalkSelectionOutcome', 'DiffResult', 'DisplayedAssertion', 'DocumentAuditReport', 'DocumentDecisionResult', 'DocumentGuideAssessment', 'DocumentMarkingRequirements', 'DocumentPartAssessment', 'DocumentPassage', 'DocumentResponseCounts', 'DocumentResponseProjection', 'DocumentUnmarkedSpan', 'DocumentWholeOccurrence', 'DocumentWholeSurface', 'EachAffix', 'EmbeddedMarkingStyle', 'ErrorDetail', 'ErrorResponse', 'EvaluationResult', 'ExplanationTrace', 'Fix', 'FormatHeaderAssociation', 'FormatSyntax', 'FormatView', 'GuideActor', 'GuideBasis', 'GuideBreakdownEntry', 'GuideCompiledDetail', 'GuideCompiledResult', 'GuideComputedRule', 'GuideContentEvaluation', 'GuideDecisionRecord', 'GuideDecisionResult', 'GuideDeterminationInput', 'GuideDuration', 'GuideFactReference', 'GuideFindingDetermination', 'GuideNomination', 'GuideRule', 'GuideRuleLink', 'GuideRuleOutcome', 'GuideRuleView', 'GuideScanResult', 'GuideScanSpan', 'GuideSelection', 'GuideStructuralView', 'GuideSummary', 'GuideTargetResult', 'GuideUnitCoverage', 'GuideUnitEvaluation', 'Health', 'InputSpan', 'LabelPresetView', 'ManualGuideSelection', 'ManualGuideSelectionInput', 'MarkingDocument', 'MarkingInput', 'MarkingValidation', 'Notice', 'PresetSuggestion', 'ProcessResult', 'Readiness', 'RecognitionCorrection', 'RecognitionResult', 'RecognitionWithCorrections', 'ReferenceSurfaceLabel', 'RenderAssessment', 'RenderFieldConflict', 'RenderResult', 'RenderedSurface', 'RuleReference', 'ScanDocumentMarkings', 'ScanLimits', 'ScanOutcome', 'ScanResult', 'SchemeScope', 'SchemeStructuralView', 'SchemeSummary', 'SuggestResult', 'SuggestionRequirement', 'Term', 'TextSpan', 'TextValueEncoding', 'TierComposition', 'TraceEntry', 'TraceInference', 'TraceRepair', 'TraceValidationIssue', 'UnreadMark', 'UnrepresentableFact', 'UnrepresentableOutput', 'TextInput', 'AggregateDocument', 'ErrorResource', 'GuideViewCategory', 'SchemeViewCategory', 'RoleFormats', 'ValidationError']:
    globals()[_model_name].model_rebuild()
del _model_name


# The contract's required members, for from_dict to check before a model
# validates a response. Generated from components.schemas; see
# _model_helpers._check_wire_shape for how a shape is read.
_WIRE_SHAPES: Dict[str, Any] = {'AccessDecision': {'r': [('granted', False), ('rules', False), ('warnings', False)],
                    'p': {'rules': {'i': 'AccessRuleResult'},
                          'warnings': {'i': 'Warning'}}},
 'AccessRequirementsDescription': {'r': [('assertions', False),
                                         ('access', False),
                                         ('scheme', False),
                                         ('appliedRules', False),
                                         ('rules', False),
                                         ('combinedAttributesNeeded', False)],
                                   'p': {'displayColor': 'ConceptColor',
                                         'assertions': {'i': 'DisplayedAssertion'},
                                         'access': 'ArtifactReference',
                                         'scheme': 'ArtifactReference',
                                         'appliedRules': {'i': 'RuleReference'},
                                         'rules': {'i': 'AccessRuleDescription'}}},
 'AccessRuleDescription': {'r': [('rule', False),
                                 ('access', False),
                                 ('scheme', False),
                                 ('name', False),
                                 ('attributesNeeded', False),
                                 ('dependsOn', False),
                                 ('overrides', False)],
                           'p': {'rule': 'RuleReference',
                                 'access': 'ArtifactReference',
                                 'scheme': 'ArtifactReference',
                                 'dependsOn': {'i': 'RuleReference'},
                                 'overrides': {'i': 'RuleReference'}}},
 'AccessRuleResult': {'r': [('name', False), ('outcome', False), ('rule', False)],
                      'p': {'rule': 'RuleReference',
                            'modernizedFrom': {'i': 'ConceptModernization'}}},
 'AccessRules': {'r': [('rules', False)],
                 'p': {'rules': {'i': 'AccessRuleDescription'}}},
 'AggregateExplanation': {'r': [('categoryId', False), ('reason', False)]},
 'AggregateResult': {'r': [('assertions', False),
                           ('rendered', False),
                           ('valid', False),
                           ('errors', False),
                           ('warnings', False),
                           ('appliedFixes', False),
                           ('notices', False)],
                     'p': {'explanations': {'i': 'AggregateExplanation'},
                           'assertions': {'i': 'Assertion'},
                           'displayColor': 'ConceptColor',
                           'errors': {'i': 'ValidationError'},
                           'warnings': {'i': 'Warning'},
                           'appliedFixes': {'i': 'Change'},
                           'notices': {'i': 'Notice'}}},
 'ArtifactReference': {'r': [('kind', False), ('id', False), ('version', False)]},
 'Assertion': {'r': [('categoryId', False),
                     ('conceptId', False),
                     ('confidence', False),
                     ('source', False)]},
 'AssertionReference': {'r': [('categoryId', False), ('conceptId', False)]},
 'AssertionSupport': {'r': [('supportId', False),
                            ('assertion', False),
                            ('rules', False),
                            ('evidence', False),
                            ('factReferences', False)],
                      'p': {'assertion': 'AssertionReference',
                            'rules': {'i': 'RuleReference'},
                            'evidence': {'i': 'ContentEvidenceSpan'},
                            'factReferences': {'i': 'GuideFactReference'}}},
 'AssessmentLimitation': {'r': [('code', False), ('reason', False)]},
 'CalendarDateValueEncoding': {'r': [('type', False),
                                     ('canonical', False),
                                     ('accepts', False)]},
 'CategoryTierMap': {'v': {'i': 'TierComposition'}, 'd': []},
 'CategoryView': {'r': [('id', False), ('label', False), ('required', False)]},
 'Change': {'r': [('kind', False), ('action', False), ('message', False)],
            'p': {'adds': {'i': 'AssertionReference'},
                  'removes': {'i': 'AssertionReference'}}},
 'CheckCoverageResult': {'r': [('covered', False),
                               ('missing', False),
                               ('missingLabels', False),
                               ('excess', False),
                               ('excessLabels', False),
                               ('rendered', False)],
                         'p': {'explanations': {'i': 'AggregateExplanation'},
                               'missing': {'i': 'Assertion'},
                               'excess': {'i': 'Assertion'},
                               'displayColor': 'ConceptColor',
                               'refusals': {'i': 'ValidationError'}}},
 'CompositeEncodingField': {'r': [('name', False), ('type', False)]},
 'CompositeValueEncoding': {'r': [('type', False), ('fields', False)],
                            'p': {'fields': {'i': 'CompositeEncodingField'}}},
 'ConceptColor': {'r': [('background', False), ('text', False)]},
 'ConceptDescription': {'r': [('conceptId', False),
                              ('categoryId', False),
                              ('name', False),
                              ('lines', False)]},
 'ConceptModernization': {'r': [('conceptId', False),
                                ('replacedConceptId', False),
                                ('conceptDisplay', False),
                                ('replacedConceptDisplay', False)]},
 'ConceptNotice': {'r': [('type', False), ('required', False), ('text', False)]},
 'ConceptSuggestion': {'r': [('kind', False),
                             ('conceptId', False),
                             ('categoryId', False),
                             ('label', False),
                             ('description', False),
                             ('name', False),
                             ('views', False),
                             ('group', False),
                             ('selected', False),
                             ('order', False)],
                       'p': {'requires': {'i': 'SuggestionRequirement'}}},
 'ConceptView': {'r': [('id', False),
                       ('name', False),
                       ('views', False),
                       ('aliases', False),
                       ('categories', False),
                       ('parents', False),
                       ('position', False)],
                 'p': {'color': 'ConceptColor',
                       'notices': {'i': 'ConceptNotice'},
                       'textInput': {'p': {'encoding': 'ValueEncoding'}}}},
 'ConditionResult': {'r': [('name', False), ('outcome', False)]},
 'ContentEvidenceSpan': {'r': [('end', False),
                               ('offsetEncoding', False),
                               ('rule', False),
                               ('start', False)],
                         'p': {'rule': 'RuleReference'}},
 'ContextAccessCheckRequest': {'r': [('userAttributes', False)],
                               'p': {'assertions': {'i': 'Assertion'}}},
 'ContextAccessDecisionResult': {'r': [('resolution', False), ('result', False)],
                                 'p': {'resolution': 'ContextResolution',
                                       'result': 'AccessDecision'}},
 'ContextAccessDescribeRequirementsRequest': {'p': {'assertions': {'i': 'Assertion'}}},
 'ContextAccessRequirementsResult': {'r': [('resolution', False), ('result', False)],
                                     'p': {'resolution': 'ContextResolution',
                                           'result': 'AccessRequirementsDescription'}},
 'ContextComponentDescriptor': {'r': [('id', False),
                                      ('version', False),
                                      ('resolvedVersion', False)],
                                'p': {'layers': {'i': 'ContextComponentDescriptor'}}},
 'ContextCrosswalkCandidate': {'r': [('id', False),
                                     ('disposition', False),
                                     ('trigger', False),
                                     ('reason', False)],
                               'p': {'mappings': {'i': 'CrosswalkMapping'}}},
 'ContextCrosswalkDescriptor': {'r': [('id', False),
                                      ('version', False),
                                      ('name', False),
                                      ('source', False),
                                      ('target', False),
                                      ('mappings', False),
                                      ('selections', False)],
                                'p': {'mappings': {'i': 'CrosswalkMapping'},
                                      'selections': {'i': 'ContextCrosswalkSelection'}}},
 'ContextCrosswalkSelection': {'r': [('id', False),
                                     ('strategy', False),
                                     ('candidates', False)],
                               'p': {'candidates': {'i': 'ContextCrosswalkCandidate'}}},
 'ContextCrosswalkTranslateRequest': {'r': [('crosswalkId', False)],
                                      'p': {'assertions': {'i': 'Assertion'}}},
 'ContextCrosswalkTranslationResult': {'r': [('resolution', False), ('result', False)],
                                       'p': {'resolution': 'ContextResolution',
                                             'result': 'CrosswalkTranslationResult'}},
 'ContextDescription': {'r': [('id', False),
                              ('version', False),
                              ('scheme', False),
                              ('schemes', False)],
                        'p': {'scheme': 'ContextComponentDescriptor',
                              'schemes': {'i': 'ContextSchemeDescriptor'},
                              'guides': {'i': 'ContextComponentDescriptor'},
                              'access': 'ContextComponentDescriptor',
                              'crosswalks': {'i': 'ContextComponentDescriptor'}}},
 'ContextDocumentAuditRequest': {'r': [('text', False)],
                                 'p': {'guideDeterminations': 'GuideDeterminationInput',
                                       'actor': 'GuideActor'}},
 'ContextDocumentAuditResult': {'r': [('resolution', False),
                                      ('responseProjection', False),
                                      ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'DocumentAuditReport',
                                      'responseProjection': 'DocumentResponseProjection'}},
 'ContextDocumentDecisionRequest': {'r': [('actor', False),
                                          ('determination', False),
                                          ('text', False)],
                                    'p': {'guideDeterminations': 'GuideDeterminationInput',
                                          'actor': 'GuideActor',
                                          'determination': 'GuideFindingDetermination'}},
 'ContextDocumentDecisionResult': {'r': [('resolution', False),
                                         ('responseProjection', False),
                                         ('result', False)],
                                   'p': {'resolution': 'ContextResolution',
                                         'result': 'DocumentDecisionResult',
                                         'responseProjection': 'DocumentResponseProjection'}},
 'ContextGuideEvaluateRequest': {'r': [('selections', False)],
                                 'p': {'selections': {'i': 'GuideSelection'}}},
 'ContextGuideEvaluationResult': {'r': [('resolution', False), ('result', False)],
                                  'p': {'resolution': 'ContextResolution',
                                        'result': 'EvaluationResult'}},
 'ContextGuideScanRequest': {'r': [('text', False)]},
 'ContextGuideScanResult': {'r': [('resolution', False), ('result', False)],
                            'p': {'resolution': 'ContextResolution',
                                  'result': {'i': 'GuideScanResult'}}},
 'ContextGuideViewResult': {'r': [('resolution', False), ('result', False)],
                            'p': {'resolution': 'ContextResolution',
                                  'result': 'GuideStructuralView'}},
 'ContextList': {'r': [('contexts', False)]},
 'ContextResolution': {'r': [('contextId', False),
                             ('resolvedVersion', False),
                             ('artifacts', False)],
                       'p': {'artifacts': {'i': 'ArtifactReference'}}},
 'ContextSchemeAggregateRequest': {'p': {'assertionSets': {'i': {'i': 'Assertion'}},
                                         'document': {'p': {'whole': 'MarkingInput'}}}},
 'ContextSchemeAggregateResult': {'r': [('resolution', False), ('result', False)],
                                  'p': {'resolution': 'ContextResolution',
                                        'result': 'AggregateResult'}},
 'ContextSchemeApplyPresetRequest': {'r': [('presetId', False)]},
 'ContextSchemeCheckCoverageRequest': {'r': [('whole', False), ('parts', False)]},
 'ContextSchemeConceptDescriptionResult': {'r': [('resolution', False),
                                                 ('result', False)],
                                           'p': {'resolution': 'ContextResolution',
                                                 'result': 'ConceptDescription'}},
 'ContextSchemeCoverageResult': {'r': [('resolution', False), ('result', False)],
                                 'p': {'resolution': 'ContextResolution',
                                       'result': 'CheckCoverageResult'}},
 'ContextSchemeDescriptor': {'r': [('selector', False),
                                   ('id', False),
                                   ('version', False),
                                   ('roles', False)]},
 'ContextSchemeDiffRequest': {'r': [('a', False), ('b', False)]},
 'ContextSchemeDiffResult': {'r': [('resolution', False), ('result', False)],
                             'p': {'resolution': 'ContextResolution',
                                   'result': 'DiffResult'}},
 'ContextSchemeExplainRequest': {'p': {'assertions': {'i': 'Assertion'},
                                       'document': 'MarkingDocument'}},
 'ContextSchemeExplainResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'ExplanationTrace'}},
 'ContextSchemeNoticesRequest': {'r': [('assertions', False)],
                                 'p': {'assertions': {'i': 'Assertion'}}},
 'ContextSchemeNoticesResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': {'i': 'Notice'}}},
 'ContextSchemeProcessRequest': {'p': {'assertions': {'i': 'Assertion'},
                                       'document': 'MarkingDocument'}},
 'ContextSchemeProcessResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'ProcessResult'}},
 'ContextSchemeRenderRequest': {'r': [('assertions', False)],
                                'p': {'assertions': {'i': 'Assertion'}}},
 'ContextSchemeRenderResult': {'r': [('resolution', False), ('result', False)],
                               'p': {'resolution': 'ContextResolution',
                                     'result': 'RenderResult'}},
 'ContextSchemeScanRequest': {'r': [('text', False)],
                              'p': {'document': 'ScanDocumentMarkings'}},
 'ContextSchemeScanResult': {'r': [('resolution', False), ('result', False)],
                             'p': {'resolution': 'ContextResolution',
                                   'result': 'ScanOutcome'}},
 'ContextSchemeSuggestForCategoriesRequest': {'r': [('assertions', False),
                                                    ('categoryIds', False)],
                                              'p': {'assertions': {'i': 'Assertion'}}},
 'ContextSchemeSuggestForCategoriesResult': {'r': [('resolution', False),
                                                   ('result', False)],
                                             'p': {'resolution': 'ContextResolution',
                                                   'result': 'SuggestResultsByCategory'}},
 'ContextSchemeSuggestRequest': {'p': {'assertions': {'i': 'Assertion'}}},
 'ContextSchemeSuggestResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'SuggestResult'}},
 'ContextSchemeValidateRequest': {'p': {'assertions': {'i': 'Assertion'},
                                        'document': 'MarkingDocument'}},
 'ContextSchemeValidateResult': {'r': [('resolution', False), ('result', False)],
                                 'p': {'resolution': 'ContextResolution',
                                       'result': 'ValidateResult'}},
 'ContextSchemeViewResult': {'r': [('resolution', False), ('result', False)],
                             'p': {'resolution': 'ContextResolution',
                                   'result': 'SchemeStructuralView'}},
 'ContextVersions': {'r': [('id', False), ('versions', False)]},
 'CrosswalkCompletedTranslationResult': {'r': [('crosswalk', False),
                                               ('outcomes', False),
                                               ('selections', False),
                                               ('source', False),
                                               ('sourceScheme', False),
                                               ('status', False),
                                               ('target', False),
                                               ('targetScheme', False)],
                                         'p': {'crosswalk': 'ArtifactReference',
                                               'sourceScheme': 'ArtifactReference',
                                               'targetScheme': 'ArtifactReference',
                                               'source': 'ValidateResult',
                                               'outcomes': {'i': 'CrosswalkOutcome'},
                                               'selections': {'i': 'CrosswalkSelectionOutcome'},
                                               'target': 'ValidateResult'}},
 'CrosswalkDescription': {'r': [('crosswalks', False)],
                          'p': {'crosswalks': {'i': 'ContextCrosswalkDescriptor'}}},
 'CrosswalkForbidMatch': {'u': [{'k': 'object',
                                 's': 'CrosswalkMappingForbidMatch',
                                 'c': {'kind': ['mapping']},
                                 'r': [('kind', False),
                                       ('mappingId', False),
                                       ('source', False),
                                       ('reason', False)]},
                                {'k': 'object',
                                 's': 'CrosswalkSelectionForbidMatch',
                                 'c': {'kind': ['selection-candidate']},
                                 'r': [('kind', False),
                                       ('selectionId', False),
                                       ('candidateId', False),
                                       ('sources', False),
                                       ('reason', False)]}]},
 'CrosswalkForbiddenTranslationResult': {'r': [('crosswalk', False),
                                               ('forbiddenBy', False),
                                               ('outcomes', False),
                                               ('selections', False),
                                               ('source', False),
                                               ('sourceScheme', False),
                                               ('status', False),
                                               ('targetScheme', False)],
                                         'p': {'crosswalk': 'ArtifactReference',
                                               'sourceScheme': 'ArtifactReference',
                                               'targetScheme': 'ArtifactReference',
                                               'source': 'ValidateResult',
                                               'outcomes': {'i': 'CrosswalkOutcome'},
                                               'selections': {'i': 'CrosswalkSelectionOutcome'},
                                               'forbiddenBy': {'i': 'CrosswalkForbidMatch'}}},
 'CrosswalkMapping': {'r': [('id', False),
                            ('source', False),
                            ('disposition', False),
                            ('reason', False)]},
 'CrosswalkMappingForbidMatch': {'r': [('kind', False),
                                       ('mappingId', False),
                                       ('source', False),
                                       ('reason', False)],
                                 'p': {'source': 'AssertionReference'}},
 'CrosswalkOutcome': {'r': [('source', False),
                            ('disposition', False),
                            ('targets', False),
                            ('reason', False)],
                      'p': {'source': 'AssertionReference',
                            'targets': {'i': 'AssertionReference'}}},
 'CrosswalkSelectionForbidMatch': {'r': [('kind', False),
                                         ('selectionId', False),
                                         ('candidateId', False),
                                         ('sources', False),
                                         ('reason', False)],
                                   'p': {'sources': {'i': 'AssertionReference'}}},
 'CrosswalkSelectionOutcome': {'r': [('selectionId', False),
                                     ('candidateId', False),
                                     ('disposition', False),
                                     ('targets', False),
                                     ('reason', False)],
                               'p': {'targets': {'i': 'AssertionReference'}}},
 'CrosswalkTranslationResult': {'u': [{'k': 'object',
                                       's': 'CrosswalkCompletedTranslationResult',
                                       'c': {'status': ['complete',
                                                        'partial',
                                                        'invalid-source']},
                                       'r': [('crosswalk', False),
                                             ('outcomes', False),
                                             ('selections', False),
                                             ('source', False),
                                             ('sourceScheme', False),
                                             ('status', False),
                                             ('target', False),
                                             ('targetScheme', False)]},
                                      {'k': 'object',
                                       's': 'CrosswalkForbiddenTranslationResult',
                                       'c': {'status': ['forbidden']},
                                       'r': [('crosswalk', False),
                                             ('forbiddenBy', False),
                                             ('outcomes', False),
                                             ('selections', False),
                                             ('source', False),
                                             ('sourceScheme', False),
                                             ('status', False),
                                             ('targetScheme', False)]}]},
 'DiffResult': {'r': [('added', False), ('removed', False), ('common', False)],
                'p': {'added': {'i': 'Assertion'},
                      'removed': {'i': 'Assertion'},
                      'common': {'i': 'Assertion'}}},
 'DisplayedAssertion': {'r': [('assertion', False), ('display', False)],
                        'p': {'assertion': 'Assertion'}},
 'DocumentAuditReport': {'r': [('markingRequirements', False),
                               ('whole', True),
                               ('wholes', False),
                               ('wholeValidation', True),
                               ('parts', False),
                               ('wholeCoversParts', True),
                               ('unmarkedSpans', False),
                               ('proceduralFlags', False),
                               ('overallVerdict', False),
                               ('vocabulary', True),
                               ('documentDigest', False),
                               ('guideAssessment', True),
                               ('limitations', False)],
                         'p': {'markingRequirements': 'DocumentMarkingRequirements',
                               'wholes': {'i': 'DocumentWholeOccurrence'},
                               'wholeValidation': 'MarkingValidation',
                               'parts': {'i': 'DocumentPartAssessment'},
                               'wholeCoversParts': 'CheckCoverageResult',
                               'unmarkedSpans': {'i': 'DocumentUnmarkedSpan'},
                               'guideAssessment': 'DocumentGuideAssessment',
                               'limitations': {'i': 'AssessmentLimitation'}}},
 'DocumentDecisionResult': {'r': [('recorded', False),
                                  ('record', False),
                                  ('report', False)],
                            'p': {'record': 'GuideDecisionRecord',
                                  'report': 'DocumentAuditReport'}},
 'DocumentGuideAssessment': {'r': [('status', False),
                                   ('guides', False),
                                   ('nominationCount', False),
                                   ('unresolvedCount', False),
                                   ('acceptedCount', False),
                                   ('rejectedCount', False),
                                   ('evidenceSpanCount', False),
                                   ('unitCoverage', False),
                                   ('determinedRequiredWhole', True),
                                   ('projectedRequiredWhole', True),
                                   ('determinedWholeCoverage', True),
                                   ('projectedWholeCoverage', True)],
                             'p': {'guides': {'i': 'GuideSummary'},
                                   'evaluation': 'GuideContentEvaluation',
                                   'unitCoverage': {'i': 'GuideUnitCoverage'},
                                   'determinedRequiredWhole': 'GuideCompiledResult',
                                   'projectedRequiredWhole': 'GuideCompiledResult',
                                   'determinedWholeCoverage': 'CheckCoverageResult',
                                   'projectedWholeCoverage': 'CheckCoverageResult'}},
 'DocumentMarkingRequirements': {'r': [('whole', False), ('part', False)]},
 'DocumentPartAssessment': {'r': [('end', False),
                                  ('marking', False),
                                  ('start', False),
                                  ('unitId', False),
                                  ('validation', False)],
                            'p': {'validation': 'MarkingValidation'}},
 'DocumentPassage': {'r': [('end', False), ('start', False)]},
 'DocumentResponseCounts': {'r': [('nominations', False),
                                  ('evidenceSpans', False),
                                  ('guideUnits', False)]},
 'DocumentResponseProjection': {'r': [('profile', False),
                                      ('detailsComplete', False),
                                      ('omittedFields', False),
                                      ('counts', False)],
                                'p': {'counts': 'DocumentResponseCounts'}},
 'DocumentUnmarkedSpan': {'r': [('end', False), ('start', False), ('unitId', False)]},
 'DocumentWholeOccurrence': {'r': [('end', False),
                                   ('marking', False),
                                   ('start', False)],
                             'p': {'surfaces': {'i': 'DocumentWholeSurface'}}},
 'DocumentWholeSurface': {'r': [('end', False),
                                ('marking', False),
                                ('scope', False),
                                ('start', False)]},
 'EmbeddedMarkingStyle': {'r': [('pattern', False), ('template', False)]},
 'ErrorDetail': {'p': {'resource': {'r': [('kind', False), ('id', False)]}}},
 'ErrorResponse': {'r': [('code', False), ('message', False)],
                   'p': {'detail': 'ErrorDetail'}},
 'EvaluationResult': {'r': [('selectedRules', False),
                            ('activeComputedRules', False),
                            ('targets', False),
                            ('breakdown', False),
                            ('contributingBreakdown', False)],
                      'p': {'selectedRules': {'i': 'GuideRule'},
                            'activeComputedRules': {'i': 'GuideRule'},
                            'targets': {'i': 'GuideTargetResult'},
                            'breakdown': {'i': 'GuideBreakdownEntry'},
                            'contributingBreakdown': {'i': 'GuideBreakdownEntry'}}},
 'ExplanationTrace': {'r': [('input', False),
                            ('schemeId', False),
                            ('entries', False),
                            ('repairs', False),
                            ('validationErrors', False),
                            ('inferences', False),
                            ('finalAssertions', False),
                            ('rendered', False)],
                      'p': {'explanations': {'i': 'AggregateExplanation'},
                            'entries': {'i': 'TraceEntry'},
                            'repairs': {'i': 'TraceRepair'},
                            'validationErrors': {'i': 'TraceValidationIssue'},
                            'inferences': {'i': 'TraceInference'},
                            'finalAssertions': {'i': 'Assertion'},
                            'displayColor': 'ConceptColor'}},
 'Fix': {'r': [('message', False),
               ('rendered', False),
               ('keeps', False),
               ('adds', False),
               ('removes', False),
               ('resolves', False)],
         'p': {'displayColor': 'ConceptColor',
               'keeps': {'i': 'AssertionReference'},
               'adds': {'i': 'AssertionReference'},
               'removes': {'i': 'AssertionReference'}}},
 'FormatHeaderAssociation': {'r': [('concept', False),
                                   ('headerCategory', False),
                                   ('category', False),
                                   ('position', False)]},
 'FormatPhrase': {'r': [('text', False), ('concepts', False)],
                  'p': {'concepts': {'i': 'AssertionReference'}}},
 'FormatSyntax': {'r': [('type', False)]},
 'FormatView': {'r': [('categoryOrder', False),
                      ('id', False),
                      ('mode', False),
                      ('surface', False)],
                'p': {'categoryTiers': 'CategoryTierMap',
                      'headers': {'i': 'FormatHeaderAssociation'},
                      'phrases': {'i': 'FormatPhrase'},
                      'syntax': 'FormatSyntax'}},
 'GuideActor': {'r': [('id', False), ('name', False)]},
 'GuideBasis': {'r': [('citation', False), ('rule', False)],
                'p': {'rule': 'RuleReference'}},
 'GuideBreakdownEntry': {'r': [('rule', False),
                               ('outcome', False),
                               ('isComputed', False),
                               ('wasOverridden', False)],
                         'p': {'rule': 'RuleReference',
                               'outcome': 'GuideRuleOutcome',
                               'overriddenBy': 'RuleReference'}},
 'GuideCompiledDetail': {'r': [('evaluation', False), ('process', False)],
                         'p': {'evaluation': 'EvaluationResult',
                               'process': 'ValidateResult'}},
 'GuideCompiledResult': {'r': [('assertions', False),
                               ('rendered', False),
                               ('valid', False),
                               ('errors', False),
                               ('warnings', False),
                               ('surfaces', False),
                               ('basis', False),
                               ('directRules', False),
                               ('computedRules', False),
                               ('overriddenRules', False),
                               ('supportIds', False)],
                         'p': {'explanations': {'i': 'AggregateExplanation'},
                               'assertions': {'i': 'Assertion'},
                               'displayColor': 'ConceptColor',
                               'errors': {'i': 'ValidationError'},
                               'warnings': {'i': 'Warning'},
                               'surfaces': {'i': 'RenderedSurface'},
                               'basis': {'i': 'GuideBasis'},
                               'directRules': {'i': 'RuleReference'},
                               'computedRules': {'i': 'GuideComputedRule'},
                               'overriddenRules': {'i': 'RuleReference'},
                               'detail': 'GuideCompiledDetail'}},
 'GuideComputedRule': {'r': [('rule', False), ('activatedBy', False)],
                       'p': {'rule': 'RuleReference',
                             'activatedBy': {'i': 'RuleReference'}}},
 'GuideContentEvaluation': {'r': [('documentDigest', False),
                                  ('nominations', False),
                                  ('determinations', False),
                                  ('manualSelections', False),
                                  ('unresolvedFindingIds', False),
                                  ('acceptedFindingIds', False),
                                  ('rejectedFindingIds', False),
                                  ('supportCatalog', False),
                                  ('units', False),
                                  ('limitations', False)],
                            'p': {'nominations': {'i': 'GuideNomination'},
                                  'determinations': {'i': 'GuideFindingDetermination'},
                                  'manualSelections': {'i': 'ManualGuideSelection'},
                                  'supportCatalog': {'i': 'AssertionSupport'},
                                  'units': {'i': 'GuideUnitEvaluation'},
                                  'limitations': {'i': 'AssessmentLimitation'}}},
 'GuideDecisionRecord': {'r': [('decisionDigest', False),
                               ('decidedAt', False),
                               ('actor', False),
                               ('findingId', False),
                               ('decision', False),
                               ('guide', False),
                               ('rule', False),
                               ('ruleName', False),
                               ('passageText', False),
                               ('passageTruncated', False),
                               ('evidence', False),
                               ('documentDigest', False),
                               ('result', True)],
                         'p': {'actor': 'GuideActor',
                               'guide': 'GuideSummary',
                               'rule': 'RuleReference',
                               'evidence': {'i': 'ContentEvidenceSpan'},
                               'result': 'GuideDecisionResult'}},
 'GuideDecisionResult': {'r': [('rendered', False),
                               ('assertions', False),
                               ('surfaces', False),
                               ('basis', False)],
                         'p': {'displayColor': 'ConceptColor',
                               'assertions': {'i': 'AssertionReference'},
                               'surfaces': {'i': 'RenderedSurface'},
                               'basis': {'i': 'GuideBasis'}}},
 'GuideDeterminationInput': {'r': [('findings', False), ('manualSelections', False)],
                             'p': {'findings': {'i': 'GuideFindingDetermination'},
                                   'manualSelections': {'i': 'ManualGuideSelectionInput'}}},
 'GuideFactReference': {'r': [('kind', False), ('factId', False)]},
 'GuideFindingDetermination': {'r': [('findingId', False), ('decision', False)]},
 'GuideNomination': {'r': [('findingId', False),
                           ('origin', False),
                           ('rule', False),
                           ('ruleName', False),
                           ('passage', False),
                           ('evidence', False),
                           ('proposedAssertions', False),
                           ('proposedRendered', False),
                           ('unitId', False),
                           ('covered', False)],
                     'p': {'rule': 'RuleReference',
                           'passage': 'DocumentPassage',
                           'evidence': {'i': 'ContentEvidenceSpan'},
                           'proposedAssertions': {'i': 'AssertionReference'},
                           'displayColor': 'ConceptColor'}},
 'GuideRule': {'r': [('rule', False), ('name', False), ('outcome', False)],
               'p': {'rule': 'RuleReference',
                     'outcome': 'GuideRuleOutcome',
                     'overrides': {'i': 'RuleReference'}}},
 'GuideRuleLink': {'r': [('rule', False), ('name', False)],
                   'p': {'rule': 'RuleReference'}},
 'GuideRuleOutcome': {'p': {'displayColor': 'ConceptColor',
                            'concepts': {'i': 'AssertionReference'}}},
 'GuideRuleView': {'r': [('rule', False),
                         ('name', False),
                         ('outcomeText', False),
                         ('isComputed', False),
                         ('matcherLabels', False),
                         ('dependsOn', False),
                         ('overrides', False)],
                   'p': {'rule': 'RuleReference',
                         'dependsOn': {'i': 'GuideRuleLink'},
                         'overrides': {'i': 'GuideRuleLink'}}},
 'GuideScanResult': {'r': [('guideId', False),
                           ('matchedKeywords', False),
                           ('name', False),
                           ('outcome', False),
                           ('rule', False),
                           ('spans', False)],
                     'p': {'rule': 'RuleReference',
                           'outcome': 'GuideRuleOutcome',
                           'overrides': {'i': 'RuleReference'},
                           'spans': {'i': 'GuideScanSpan'}}},
 'GuideScanSpan': {'r': [('span', False)], 'p': {'span': 'TextSpan'}},
 'GuideSelection': {'r': [('guideId', False), ('ruleIds', False)]},
 'GuideStructuralView': {'r': [('id', False),
                               ('name', False),
                               ('description', False),
                               ('categories', False),
                               ('uncategorized', False)],
                         'p': {'categories': {'i': {'r': [('id', False),
                                                          ('label', False),
                                                          ('items', False)],
                                                    'p': {'items': {'i': 'GuideRuleView'}}}},
                               'uncategorized': {'i': 'GuideRuleView'}}},
 'GuideSummary': {'r': [('id', False),
                        ('kind', False),
                        ('name', False),
                        ('version', False)]},
 'GuideTargetResult': {'r': [('scheme', False),
                             ('effectiveMarkings', False),
                             ('rendered', False)],
                       'p': {'scheme': 'ArtifactReference',
                             'displayColor': 'ConceptColor',
                             'explanations': {'i': 'AggregateExplanation'}}},
 'GuideUnitCoverage': {'r': [('unitId', False),
                             ('determinedCoverage', True),
                             ('projectedCoverage', True)],
                       'p': {'determinedCoverage': 'CheckCoverageResult',
                             'projectedCoverage': 'CheckCoverageResult'}},
 'GuideUnitEvaluation': {'r': [('determined', True),
                               ('end', False),
                               ('projected', True),
                               ('start', False),
                               ('unitId', False)],
                         'p': {'determined': 'GuideCompiledResult',
                               'projected': 'GuideCompiledResult'}},
 'Health': {'r': [('status', False),
                  ('engineVersion', False),
                  ('openapiVersion', False),
                  ('abiVersion', False)]},
 'InputSpan': {'r': [('span', False), ('text', False)], 'p': {'span': 'TextSpan'}},
 'LabelPresetView': {'r': [('id', False), ('label', False)]},
 'ManualGuideSelection': {'r': [('documentDigest', False),
                                ('evidence', False),
                                ('reason', False),
                                ('rule', False),
                                ('selectionId', False)],
                          'p': {'rule': 'RuleReference',
                                'evidence': {'i': 'ContentEvidenceSpan'}}},
 'ManualGuideSelectionInput': {'r': [('documentDigest', False),
                                     ('rule', False),
                                     ('evidence', False),
                                     ('reason', False)],
                               'p': {'rule': 'RuleReference',
                                     'evidence': {'i': 'ContentEvidenceSpan'}}},
 'MarkingDocument': {'p': {'whole': 'MarkingInput'}},
 'MarkingInput': {'p': {'assertions': {'i': 'Assertion'}}},
 'MarkingValidation': {'r': [('assertions', False),
                             ('recognition', False),
                             ('valid', False),
                             ('inputWasValid', False),
                             ('errors', False),
                             ('proposedFixes', False),
                             ('appliedFixes', False),
                             ('rendered', False)],
                       'p': {'assertions': {'i': 'Assertion'},
                             'recognition': 'RecognitionResult',
                             'errors': {'i': 'ValidationError'},
                             'proposedFixes': {'i': 'Fix'},
                             'appliedFixes': {'i': 'Change'},
                             'displayColor': 'ConceptColor'}},
 'Notice': {'r': [('conceptId', False),
                  ('conceptName', False),
                  ('type', False),
                  ('text', False),
                  ('required', False)]},
 'PresetSuggestion': {'r': [('kind', False),
                            ('presetId', False),
                            ('label', False),
                            ('name', False),
                            ('description', False),
                            ('group', False)],
                      'p': {'displayColor': 'ConceptColor'}},
 'ProcessResult': {'r': [('appliedFixes', False),
                         ('assertions', False),
                         ('assessment', False),
                         ('errors', False),
                         ('inputWasValid', False),
                         ('notices', False),
                         ('proposedFixes', False),
                         ('rendered', False),
                         ('renders', False),
                         ('valid', False),
                         ('warnings', False)],
                   'p': {'explanations': {'i': 'AggregateExplanation'},
                         'assertions': {'i': 'Assertion'},
                         'errors': {'i': 'ValidationError'},
                         'warnings': {'i': 'Warning'},
                         'appliedFixes': {'i': 'Change'},
                         'assessment': 'RenderAssessment',
                         'recognition': 'RecognitionWithCorrections',
                         'notices': {'i': 'Notice'},
                         'displayColor': 'ConceptColor',
                         'conditionResults': {'i': 'ConditionResult'},
                         'proposedFixes': {'i': 'Fix'},
                         'renders': 'RenderResultsByFormat',
                         'suggestionsFor': 'SuggestResultsByCategory'}},
 'Readiness': {'r': [('status', False)]},
 'RecognitionCorrection': {'r': [('span', False),
                                 ('original', False),
                                 ('replacement', False),
                                 ('reason', False)],
                           'p': {'span': 'TextSpan'}},
 'RecognitionResult': {'r': [('status', False), ('unmatched', False)],
                       'p': {'unmatched': {'i': 'InputSpan'}}},
 'RecognitionWithCorrections': {'r': [('corrections', False),
                                      ('status', False),
                                      ('unmatched', False)],
                                'p': {'unmatched': {'i': 'InputSpan'},
                                      'corrections': {'i': 'RecognitionCorrection'}}},
 'ReferenceSurfaceLabel': {'r': [('singular', False), ('plural', False)]},
 'RenderAssessment': {'r': [('emitted', False),
                            ('omitted', False),
                            ('collapsed', False),
                            ('conflicts', False),
                            ('unrepresentable', False)],
                      'p': {'emitted': {'i': 'AssertionReference'},
                            'omitted': {'i': 'AssertionReference'},
                            'collapsed': {'i': {'i': 'AssertionReference'}},
                            'conflicts': {'i': 'RenderFieldConflict'},
                            'unrepresentable': {'i': 'UnrepresentableValue'}}},
 'RenderFieldConflict': {'r': [('field', False), ('assertions', False)],
                         'p': {'assertions': {'i': 'AssertionReference'}}},
 'RenderResult': {'r': [('rendered', False), ('assessment', False)],
                  'p': {'assessment': 'RenderAssessment',
                        'displayColor': 'ConceptColor'}},
 'RenderResultsByFormat': {'v': 'RenderResult', 'd': []},
 'RenderedSurface': {'r': [('scope', False),
                           ('label', False),
                           ('rendered', False),
                           ('valid', False),
                           ('errors', False)],
                     'p': {'displayColor': 'ConceptColor',
                           'errors': {'i': 'ValidationError'}}},
 'RuleReference': {'r': [('artifact', False), ('ruleId', False), ('ruleDigest', False)],
                   'p': {'artifact': 'ArtifactReference'}},
 'ScanDocumentMarkings': {'p': {'whole': 'MarkingInput'}},
 'ScanLimits': {'r': [('status', False), ('regionsFound', False)]},
 'ScanOutcome': {'r': [('results', False),
                       ('unread', False),
                       ('unmarked', False),
                       ('limits', False)],
                 'p': {'results': {'i': 'ScanResult'},
                       'unread': {'i': 'UnreadMark'},
                       'unmarked': {'i': 'TextSpan'},
                       'limits': 'ScanLimits'}},
 'ScanResult': {'r': [('marking', False),
                      ('span', False),
                      ('validation', False),
                      ('proposedFixes', False),
                      ('defaultOutputFormat', False),
                      ('wrapped', False),
                      ('role', False)],
                'p': {'span': 'TextSpan',
                      'validation': 'ValidateResult',
                      'proposedFixes': {'i': 'Fix'}}},
 'SchemeScope': {'r': [('id', False), ('label', False)]},
 'SchemeStructuralView': {'r': [('id', False),
                                ('name', False),
                                ('description', False),
                                ('categories', False),
                                ('uncategorized', False)],
                          'p': {'categories': {'i': {'r': [('id', False),
                                                           ('label', False),
                                                           ('items', False)],
                                                     'p': {'items': {'i': 'ConceptView'}}}},
                                'uncategorized': {'i': 'ConceptView'}}},
 'SchemeSummary': {'r': [('id', False),
                         ('version', False),
                         ('name', False),
                         ('hasParts', False),
                         ('hasWholeCategoryRequirements', False),
                         ('referenceSurfaceLabel', False)],
                   'p': {'referenceSurfaceLabel': 'ReferenceSurfaceLabel',
                         'roleFormats': {'r': [('whole', False), ('part', False)]},
                         'embeddedMarking': {'i': 'EmbeddedMarkingStyle'}}},
 'SuggestResult': {'r': [('suggestions', False), ('warnings', False)],
                   'p': {'suggestions': {'i': 'Suggestion'},
                         'warnings': {'i': 'Warning'}}},
 'SuggestResultsByCategory': {'v': 'SuggestResult', 'd': []},
 'Suggestion': {'u': [{'k': 'object',
                       's': 'ConceptSuggestion',
                       'c': {'kind': ['concept'], 'source': ['parse', 'alias']},
                       'r': [('kind', False),
                             ('conceptId', False),
                             ('categoryId', False),
                             ('label', False),
                             ('description', False),
                             ('name', False),
                             ('views', False),
                             ('group', False),
                             ('selected', False),
                             ('order', False)]},
                      {'k': 'object',
                       's': 'PresetSuggestion',
                       'c': {'kind': ['preset']},
                       'r': [('kind', False),
                             ('presetId', False),
                             ('label', False),
                             ('name', False),
                             ('description', False),
                             ('group', False)]}]},
 'SuggestionRequirement': {'r': [('conceptId', False), ('display', False)]},
 'TextSpan': {'r': [('start', False), ('end', False)]},
 'TextValueEncoding': {'r': [('type', False)]},
 'TierComposition': {'r': [('tier', False), ('attachedBy', False)]},
 'TraceEntry': {'r': [('stage', False), ('action', False), ('detail', False)]},
 'TraceInference': {'r': [('ruleId', False),
                          ('conceptId', False),
                          ('explanation', False)]},
 'TraceRepair': {'r': [('ruleId', False),
                       ('description', False),
                       ('before', False),
                       ('after', False)]},
 'TraceValidationIssue': {'r': [('kind', False), ('message', False)]},
 'UnreadMark': {'r': [('text', False),
                      ('span', False),
                      ('inner', False),
                      ('proposedFixes', False),
                      ('leading', False)],
                'p': {'span': 'TextSpan',
                      'errors': {'i': 'ValidationError'},
                      'proposedFixes': {'i': 'Fix'}}},
 'UnrepresentableFact': {'r': [('categoryId', False),
                               ('conceptId', False),
                               ('reason', False)]},
 'UnrepresentableOutput': {'r': [('output', False), ('reason', False)]},
 'UnrepresentableValue': {'u': [{'k': 'object',
                                 's': 'UnrepresentableFact',
                                 'c': {'reason': ['unframable',
                                                  'reserved-literal',
                                                  'ambiguous-identity',
                                                  'no-field',
                                                  'no-view',
                                                  'value-lossy']},
                                 'r': [('categoryId', False),
                                       ('conceptId', False),
                                       ('reason', False)]},
                                {'k': 'object',
                                 's': 'UnrepresentableOutput',
                                 'c': {'reason': ['unresolved-context',
                                                  'ambiguous-representation']},
                                 'r': [('output', False), ('reason', False)]}]},
 'ValidateResult': {'r': [('assertions', False),
                          ('valid', False),
                          ('inputWasValid', False),
                          ('errors', False),
                          ('warnings', False),
                          ('appliedFixes', False),
                          ('rendered', False),
                          ('assessment', False),
                          ('notices', False)],
                    'p': {'explanations': {'i': 'AggregateExplanation'},
                          'assertions': {'i': 'Assertion'},
                          'errors': {'i': 'ValidationError'},
                          'warnings': {'i': 'Warning'},
                          'appliedFixes': {'i': 'Change'},
                          'assessment': 'RenderAssessment',
                          'recognition': 'RecognitionResult',
                          'notices': {'i': 'Notice'},
                          'displayColor': 'ConceptColor'}},
 'ValidationError': {'r': [('id', False), ('kind', False), ('message', False)],
                     'p': {'affectedConcepts': {'i': 'AssertionReference'},
                           'didYouMean': {'i': 'AssertionReference'}}},
 'ValueEncoding': {'u': [{'k': 'object',
                          's': 'TextValueEncoding',
                          'c': {'type': ['text']},
                          'r': [('type', False)]},
                         {'k': 'object',
                          's': 'CalendarDateValueEncoding',
                          'c': {'type': ['calendar-date'], 'canonical': ['YYYY-MM-DD']},
                          'r': [('type', False),
                                ('canonical', False),
                                ('accepts', False)]},
                         {'k': 'object',
                          's': 'CompositeValueEncoding',
                          'c': {'type': ['composite']},
                          'r': [('type', False), ('fields', False)]}]},
 'Warning': {'r': [('kind', False), ('message', False)]}}

# The OpenAPI component each public model is generated from, where
# it has one. A component that requires nothing has no table entry.
_MODEL_SHAPES: Dict[str, str] = {
    'Warning': 'Warning',
    'ValidateResult': 'ValidateResult',
    'AccessDecision': 'AccessDecision',
    'AccessRequirementsDescription': 'AccessRequirementsDescription',
    'AccessRuleDescription': 'AccessRuleDescription',
    'AccessRuleResult': 'AccessRuleResult',
    'AccessRules': 'AccessRules',
    'AggregateExplanation': 'AggregateExplanation',
    'AggregateResult': 'AggregateResult',
    'ArtifactReference': 'ArtifactReference',
    'Assertion': 'Assertion',
    'AssertionReference': 'AssertionReference',
    'AssertionSupport': 'AssertionSupport',
    'AssessmentLimitation': 'AssessmentLimitation',
    'CalendarDateValueEncoding': 'CalendarDateValueEncoding',
    'CategoryView': 'CategoryView',
    'Change': 'Change',
    'CheckCoverageResult': 'CheckCoverageResult',
    'CompositeEncodingField': 'CompositeEncodingField',
    'CompositeValueEncoding': 'CompositeValueEncoding',
    'ConceptColor': 'ConceptColor',
    'ConceptDescription': 'ConceptDescription',
    'ConceptModernization': 'ConceptModernization',
    'ConceptNotice': 'ConceptNotice',
    'ConceptSuggestion': 'ConceptSuggestion',
    'ConceptView': 'ConceptView',
    'ConditionResult': 'ConditionResult',
    'ContentEvidenceSpan': 'ContentEvidenceSpan',
    'ContextAccessCheckRequest': 'ContextAccessCheckRequest',
    'ContextAccessDecisionResult': 'ContextAccessDecisionResult',
    'ContextAccessDescribeRequirementsRequest': 'ContextAccessDescribeRequirementsRequest',
    'ContextAccessRequirementsResult': 'ContextAccessRequirementsResult',
    'ContextComponentDescriptor': 'ContextComponentDescriptor',
    'ContextCrosswalkCandidate': 'ContextCrosswalkCandidate',
    'ContextCrosswalkDescriptor': 'ContextCrosswalkDescriptor',
    'ContextCrosswalkSelection': 'ContextCrosswalkSelection',
    'ContextCrosswalkTranslateRequest': 'ContextCrosswalkTranslateRequest',
    'ContextCrosswalkTranslationResult': 'ContextCrosswalkTranslationResult',
    'ContextDescription': 'ContextDescription',
    'ContextDocumentAuditRequest': 'ContextDocumentAuditRequest',
    'ContextDocumentAuditResult': 'ContextDocumentAuditResult',
    'ContextDocumentDecisionRequest': 'ContextDocumentDecisionRequest',
    'ContextDocumentDecisionResult': 'ContextDocumentDecisionResult',
    'ContextGuideEvaluateRequest': 'ContextGuideEvaluateRequest',
    'ContextGuideEvaluationResult': 'ContextGuideEvaluationResult',
    'ContextGuideScanRequest': 'ContextGuideScanRequest',
    'ContextGuideScanResult': 'ContextGuideScanResult',
    'ContextGuideViewResult': 'ContextGuideViewResult',
    'ContextList': 'ContextList',
    'ContextResolution': 'ContextResolution',
    'ContextSchemeAggregateRequest': 'ContextSchemeAggregateRequest',
    'ContextSchemeAggregateResult': 'ContextSchemeAggregateResult',
    'ContextSchemeApplyPresetRequest': 'ContextSchemeApplyPresetRequest',
    'ContextSchemeCheckCoverageRequest': 'ContextSchemeCheckCoverageRequest',
    'ContextSchemeConceptDescriptionResult': 'ContextSchemeConceptDescriptionResult',
    'ContextSchemeCoverageResult': 'ContextSchemeCoverageResult',
    'ContextSchemeDescriptor': 'ContextSchemeDescriptor',
    'ContextSchemeDiffRequest': 'ContextSchemeDiffRequest',
    'ContextSchemeDiffResult': 'ContextSchemeDiffResult',
    'ContextSchemeExplainRequest': 'ContextSchemeExplainRequest',
    'ContextSchemeExplainResult': 'ContextSchemeExplainResult',
    'ContextSchemeNoticesRequest': 'ContextSchemeNoticesRequest',
    'ContextSchemeNoticesResult': 'ContextSchemeNoticesResult',
    'ContextSchemeProcessRequest': 'ContextSchemeProcessRequest',
    'ContextSchemeProcessResult': 'ContextSchemeProcessResult',
    'ContextSchemeRenderRequest': 'ContextSchemeRenderRequest',
    'ContextSchemeRenderResult': 'ContextSchemeRenderResult',
    'ContextSchemeScanRequest': 'ContextSchemeScanRequest',
    'ContextSchemeScanResult': 'ContextSchemeScanResult',
    'ContextSchemeSuggestForCategoriesRequest': 'ContextSchemeSuggestForCategoriesRequest',
    'ContextSchemeSuggestForCategoriesResult': 'ContextSchemeSuggestForCategoriesResult',
    'ContextSchemeSuggestRequest': 'ContextSchemeSuggestRequest',
    'ContextSchemeSuggestResult': 'ContextSchemeSuggestResult',
    'ContextSchemeValidateRequest': 'ContextSchemeValidateRequest',
    'ContextSchemeValidateResult': 'ContextSchemeValidateResult',
    'ContextSchemeViewResult': 'ContextSchemeViewResult',
    'ContextVersions': 'ContextVersions',
    'CrosswalkCompletedTranslationResult': 'CrosswalkCompletedTranslationResult',
    'CrosswalkDescription': 'CrosswalkDescription',
    'CrosswalkForbiddenTranslationResult': 'CrosswalkForbiddenTranslationResult',
    'CrosswalkMapping': 'CrosswalkMapping',
    'CrosswalkMappingForbidMatch': 'CrosswalkMappingForbidMatch',
    'CrosswalkOutcome': 'CrosswalkOutcome',
    'CrosswalkSelectionForbidMatch': 'CrosswalkSelectionForbidMatch',
    'CrosswalkSelectionOutcome': 'CrosswalkSelectionOutcome',
    'DiffResult': 'DiffResult',
    'DisplayedAssertion': 'DisplayedAssertion',
    'DocumentAuditReport': 'DocumentAuditReport',
    'DocumentDecisionResult': 'DocumentDecisionResult',
    'DocumentGuideAssessment': 'DocumentGuideAssessment',
    'DocumentMarkingRequirements': 'DocumentMarkingRequirements',
    'DocumentPartAssessment': 'DocumentPartAssessment',
    'DocumentPassage': 'DocumentPassage',
    'DocumentResponseCounts': 'DocumentResponseCounts',
    'DocumentResponseProjection': 'DocumentResponseProjection',
    'DocumentUnmarkedSpan': 'DocumentUnmarkedSpan',
    'DocumentWholeOccurrence': 'DocumentWholeOccurrence',
    'DocumentWholeSurface': 'DocumentWholeSurface',
    'EachAffix': 'EachAffix',
    'EmbeddedMarkingStyle': 'EmbeddedMarkingStyle',
    'ErrorDetail': 'ErrorDetail',
    'ErrorResponse': 'ErrorResponse',
    'EvaluationResult': 'EvaluationResult',
    'ExplanationTrace': 'ExplanationTrace',
    'Fix': 'Fix',
    'FormatHeaderAssociation': 'FormatHeaderAssociation',
    'FormatSyntax': 'FormatSyntax',
    'FormatView': 'FormatView',
    'GuideActor': 'GuideActor',
    'GuideBasis': 'GuideBasis',
    'GuideBreakdownEntry': 'GuideBreakdownEntry',
    'GuideCompiledDetail': 'GuideCompiledDetail',
    'GuideCompiledResult': 'GuideCompiledResult',
    'GuideComputedRule': 'GuideComputedRule',
    'GuideContentEvaluation': 'GuideContentEvaluation',
    'GuideDecisionRecord': 'GuideDecisionRecord',
    'GuideDecisionResult': 'GuideDecisionResult',
    'GuideDeterminationInput': 'GuideDeterminationInput',
    'GuideDuration': 'GuideDuration',
    'GuideFactReference': 'GuideFactReference',
    'GuideFindingDetermination': 'GuideFindingDetermination',
    'GuideNomination': 'GuideNomination',
    'GuideRule': 'GuideRule',
    'GuideRuleLink': 'GuideRuleLink',
    'GuideRuleOutcome': 'GuideRuleOutcome',
    'GuideRuleView': 'GuideRuleView',
    'GuideScanResult': 'GuideScanResult',
    'GuideScanSpan': 'GuideScanSpan',
    'GuideSelection': 'GuideSelection',
    'GuideStructuralView': 'GuideStructuralView',
    'GuideSummary': 'GuideSummary',
    'GuideTargetResult': 'GuideTargetResult',
    'GuideUnitCoverage': 'GuideUnitCoverage',
    'GuideUnitEvaluation': 'GuideUnitEvaluation',
    'Health': 'Health',
    'InputSpan': 'InputSpan',
    'LabelPresetView': 'LabelPresetView',
    'ManualGuideSelection': 'ManualGuideSelection',
    'ManualGuideSelectionInput': 'ManualGuideSelectionInput',
    'MarkingDocument': 'MarkingDocument',
    'MarkingInput': 'MarkingInput',
    'MarkingValidation': 'MarkingValidation',
    'Notice': 'Notice',
    'PresetSuggestion': 'PresetSuggestion',
    'ProcessResult': 'ProcessResult',
    'Readiness': 'Readiness',
    'RecognitionCorrection': 'RecognitionCorrection',
    'RecognitionResult': 'RecognitionResult',
    'RecognitionWithCorrections': 'RecognitionWithCorrections',
    'ReferenceSurfaceLabel': 'ReferenceSurfaceLabel',
    'RenderAssessment': 'RenderAssessment',
    'RenderFieldConflict': 'RenderFieldConflict',
    'RenderResult': 'RenderResult',
    'RenderedSurface': 'RenderedSurface',
    'RuleReference': 'RuleReference',
    'ScanDocumentMarkings': 'ScanDocumentMarkings',
    'ScanLimits': 'ScanLimits',
    'ScanOutcome': 'ScanOutcome',
    'ScanResult': 'ScanResult',
    'SchemeScope': 'SchemeScope',
    'SchemeStructuralView': 'SchemeStructuralView',
    'SchemeSummary': 'SchemeSummary',
    'SuggestResult': 'SuggestResult',
    'SuggestionRequirement': 'SuggestionRequirement',
    'Term': 'Term',
    'TextSpan': 'TextSpan',
    'TextValueEncoding': 'TextValueEncoding',
    'TierComposition': 'TierComposition',
    'TraceEntry': 'TraceEntry',
    'TraceInference': 'TraceInference',
    'TraceRepair': 'TraceRepair',
    'TraceValidationIssue': 'TraceValidationIssue',
    'UnreadMark': 'UnreadMark',
    'UnrepresentableFact': 'UnrepresentableFact',
    'UnrepresentableOutput': 'UnrepresentableOutput',
    'ValidationError': 'ValidationError',
}
