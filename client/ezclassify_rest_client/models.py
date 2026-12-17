# Code generated from vendored contracts@048b6b0283510ad34c82bba755e412489e8f4019401363a79636b8532412d98f. DO NOT EDIT.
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
    """How the assertion was produced: `certain` when read or handed in as stated,
    `inferred` when an inference rule added it, or `repaired` when the engine added or
    rewrote it while repairing the marking.
    """

    certain = 'certain'
    inferred = 'inferred'
    repaired = 'repaired'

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

class RuleReference(_WireModel):
    """Identifies the exact resolved semantics of one policy rule."""

    artifact: ArtifactReference
    """Artifact that owns the rule."""
    rule_id: str = Field(alias='ruleId')
    """Rule identifier within the owning artifact."""
    rule_digest: str = Field(alias='ruleDigest')
    """RFC 8785/SHA-256 digest of the canonical resolved rule content."""

class AssertionReference(_WireModel):
    """Compact reference to an assertion without engine-production metadata."""

    category_id: str = Field(alias='categoryId')
    """Category containing the asserted concept."""
    concept_id: str = Field(alias='conceptId')
    """Asserted concept identifier."""
    value: Optional[str] = None
    """Captured value for value-bearing concepts."""

class AccessOperand(_WireModel):
    """Typed operand captured while an access rule is evaluated."""

    source: Union[Literal['subject', 'context', 'assertion', 'literal'], str]
    """Source domain from which the value was read."""
    path: Optional[str] = None
    """Dot-path for subject or context operands."""
    category_id: Optional[str] = Field(default=None, alias='categoryId')
    """Category addressed by an assertion operand."""
    assertions: Optional[List[AssertionReference]] = None
    """Assertions addressed by an assertion operand."""
    value: Optional[Any] = None
    """Literal or resolved opaque value."""

class AccessComparisonResult(_WireModel):
    """Machine-readable result of one access-rule comparison."""

    left: AccessOperand
    """Left comparison operand."""
    operator: str
    """Policy operator applied to the operands."""
    right: AccessOperand
    """Right comparison operand."""
    matched: StrictBool
    """Whether the comparison succeeded."""
    missing: Optional[List[Any]] = None
    """Required values missing from the evaluated operand, when applicable."""

class AccessRuleActivation(_WireModel):
    """Machine-readable record of why an access rule activated."""

    matched: StrictBool
    """Whether the rule's activation predicate matched."""
    assertions: List[AssertionReference]
    """Assertions that activated the rule."""
    context_paths: List[str] = Field(alias='contextPaths')
    """Context paths consulted by activation."""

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
    it settles a marking: `infer`, and `repair` with a `sourceRule`, a fact a scheme
    rule adds; `default`, a category's default concept; and `context`, a value a part
    took from its whole. When validate, process or explain settles a marking, a fact
    handed in under one of them is set aside and comes back only if the engine derives
    it again, so no label can make a removal silent.

    Every other label is the author's statement and is kept as given: `parse` (read from
    text), `user` (handed in by a caller), `aggregate` (a value a rollup states as its
    own, even one a contributor derived or took from its whole), every other label the
    engine writes on a result, and any label a caller or host chooses, such as `stated`.
    """
    source_rule: Optional[str] = Field(default=None, alias='sourceRule')
    """The id of the scheme rule that produced this assertion, when one did. Otherwise an
    engine-owned id beginning with `_`, set when the scheme's structure, not a rule,
    added the assertion. The engine writes two: `_tier_child_requires_parent` (a tier
    parent required by a stated child) and `_header_of_stated_member` (a header filled
    in for a stated member). A scheme rule id never begins with `_`.
    """
    value: Optional[str] = None
    """The value of a concept that takes one (`text_input`).

    A value handed in is read the way a value in text is: it settles in the spelling the
    concept's encoding stores. One the encoding cannot read is reported as the error
    `_invalid_assertion_value`, and a concept that takes a value, handed in with none,
    as `_missing_assertion_value`. See `ValidationError`.
    """

class ValidationError(_WireModel):
    """A constraint violation detected during validation, referencing the constraint ID and
    a human-readable message.

    Carried in the `errors` of every result that judges a marking. `constraintId`
    identifies the rule that fired; `message` is human-readable. Every entry sets
    `valid` to `false`; advisories are warnings, not errors. Use `categoryId` and
    `affectedConcepts` to highlight the specific UI elements involved.

    Two of the ids the engine keeps for itself are for a fact a caller hands in that
    cannot be settled as given: `_missing_assertion_value`, a concept that takes a value
    handed in with none, and `_invalid_assertion_value`, a value the concept's encoding
    cannot read. Each is an error on the result, not a refused request: the fact is left
    out of the settled marking and named in `affectedConcepts`.

    Another, `_exceeds_whole`, is a part that carries more than the whole it is read in:
    the whole does not cover a value the part holds, carries one the part does not
    allow, or, in a category a rollup pipeline resolves, would change if rolled up with
    the part. It is given only for a part that is valid on its own, read in a whole that
    reads and is valid. `affectedConcepts` names every finding, and no fix answers it.
    See `ProcessingContext.partOf`.

    And `_stand_in_requires_whole` is a part that leaves a category to a stand-in, a
    concept that declares `stands_for_whole`, with no verified whole to take the values
    from. `affectedConcepts` names the stand-in and `categoryId` its category.
    """

    affected_concepts: Optional[List[str]] = Field(default=None, alias='affectedConcepts')
    """Concept IDs involved in this validation failure."""
    category_id: Optional[str] = Field(default=None, alias='categoryId')
    """Category ID this error relates to (when determinable from the constraint)."""
    constraint_id: str = Field(alias='constraintId')
    """The id of the constraint that was violated: a scheme rule's id, or an
    engine-reserved id beginning with `_`.
    """
    did_you_mean: Optional[List[str]] = Field(default=None, alias='didYouMean')
    """The ids of the concepts the unread token was likely meant as. Never empty. They are
    ids for a program to act on, not spellings to show an author: `message` gives the
    same hint in words, naming the spellings.

    Set only on an `_unmatched_token` error, which is about one token the engine could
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
    message: str
    """What is wrong, in words a person can act on."""

class EngineWarning(_WireModel):
    """A non-blocking informational signal surfaced in a result's `warnings`.

    Unlike `ValidationError`, warnings never affect `valid`. `kind: 'deprecation'` fires
    when a deprecated concept is asserted, and `replacement` names a suggested successor
    concept. `kind: 'rule'` fires when a scheme's authored `warn` rule matches the
    marking, with the rule's id as `ruleId`. `kind: 'notice'` is the engine speaking
    about the operation itself rather than about anything the scheme declares; its
    `ruleId`, when present, is an engine-reserved id beginning with `_`, the same
    convention a `ValidationError` follows.

    A marking's warnings come in a fixed order: deprecations first, then the scheme's
    rule warnings in the order the scheme declares its rules, then the engine's notices.
    An aggregate's warnings are about the rolled-up marking, not about each marking that
    fed it.
    """

    category_id: Optional[str] = Field(default=None, alias='categoryId')
    """Category this warning relates to (when applicable)"""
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
    """The scheme rule that gave a `rule` warning, or the engine-reserved id of a `notice`.
    Absent on a deprecation warning.
    """

class FixConceptReference(_WireModel):
    """Stable reference to a concept a fix or change touches."""

    category_id: str = Field(alias='categoryId')
    """Owning category identifier."""
    concept_id: str = Field(alias='conceptId')
    """Concept identifier."""

class Fix(_WireModel):
    """One way to make the marking valid. Every change in it answers an error.

    A fix is a whole marking, not a patch: `rendered` is the complete marking the author
    would end up with. The engine proves each one before offering it: it reads the
    marking back, judges it the way it judges any input, and offers only those that read
    back valid.
    """

    adds: List[FixConceptReference]
    """Concepts introduced by the correction."""
    keeps: List[FixConceptReference]
    """Concepts of the author's marking this fix keeps."""
    message: str
    """What this fix does, in words."""
    removes: List[FixConceptReference]
    """Concepts of the author's marking this fix removes because an error names them."""
    rendered: str
    """The complete corrected marking, verified by reading it back. For a wrapped scan
    occurrence this replaces the inner text only.
    """

class Change(_WireModel):
    """A change the engine actually made while processing. Lives in `appliedFixes`; a
    declined addition is not a change.
    """

    action: Union[Literal['add', 'remove', 'replace', 'reorder'], str]
    """'add' (only `add` set), 'remove' (only `remove` set), 'replace' (both), 'reorder'
    (neither: the input parsed via a tolerant rule; the canonical form is in the
    result's `rendered`).
    """
    add: Optional[List[FixConceptReference]] = None
    """Concepts the change added. Set for `add` and `replace`."""
    message: str
    """What the change did, in words."""
    remove: Optional[List[FixConceptReference]] = None
    """Concepts the change removed. Set for `remove` and `replace`."""
    rule_id: str = Field(alias='ruleId')
    """Rule that made this change: a scheme rule's id, or an id the engine keeps for a
    change no scheme rule names.

    `_recognition_role` is one of them: the text was read as a view of one role, for a
    request whose context names the other. See `ValidateResult.inputWasValid`, and
    `ValidateResult.appliedFixes` for how it is shown.
    """
    trigger_concept_ids: Optional[List[str]] = Field(default=None, alias='triggerConceptIds')
    """Concept IDs whose presence triggered the rule that made this change."""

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

class AggregateExplanation(_WireModel):
    """One decision in a rollup. Later steps can replace an intermediate result. Read the
    final marking from the result that carries these decisions.
    """

    operation: str
    """The rollup operator or pipeline action that made the decision."""
    category: str
    """Id of the category the decision concerns."""
    reason: str
    """Why the operation produced this outcome for the contributing markings."""
    concepts: Optional[List[str]] = None
    """Concept ids selected or affected by the operation."""
    intersection: Optional[List[str]] = None
    """Concept ids common to the contributors before any fallback. An empty array means
    they shared no concept in the intersection.
    """
    categories: Optional[List[str]] = None
    """Category ids considered together by a cross-category operation."""
    fallback_applied: Optional[str] = Field(default=None, alias='fallbackApplied')
    """Id of the concept the scheme substituted for the intersection."""
    scheme_id: Optional[str] = Field(default=None, alias='schemeId')
    """Target scheme id when the evaluation combines results from several schemes."""
    pipeline_id: Optional[str] = Field(default=None, alias='pipelineId')
    """Id of the rollup pipeline that made this decision."""
    step: Optional[int] = None
    """One-based position of the step within its pipeline."""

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
    not both. The role departure, `_recognition_role`, is about the whole text: it has
    no span and no entry in `recognition.corrections`, so it is reported only here, and
    a display that shows corrections in place of this list still shows it.
    """
    assertions: List[Assertion]
    """The facts the marking states, as the engine settled them.

    Listed in print order: the order the rendered marking places each concept; a concept
    the rendering leaves out appears where it would print. A concept the rendering has
    no place for at all follows the others of its category, or comes last when its
    category has none, in the order the scheme declares.
    """
    assessment: Dict[str, Any]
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
    """How the supplied `parts` combined for comparison with the whole. Omitted when the
    engine made no rollup decisions for those parts.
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

    Text is also not right as written when the request's context names a role and
    recognition decided the text is a view of the other role, as `recognition.role`
    reports. The result carries that departure in `appliedFixes` under
    `_recognition_role`, and `valid` is judged as it would be without it. A request that
    names its input format has said which view the text is: the text is judged as that
    view, and no role departure is raised. On a scan region and on a marking a document
    audit judges, the role the marking's place gives it stands for the context's role: a
    region found inside a wrapper is a part, and an audit judges each marking in the
    role it has in the document.
    """
    notices: List[Notice]
    """The notices the scheme attaches to the concepts in `assertions`, collected the same
    way `SchemeEngine.collectNotices()` collects them. Always present, empty when the
    marking carries none, so a consumer can read the field without checking that it
    exists.
    """
    recognition: Optional[Dict[str, Any]] = None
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
    less, so validate and process give the same `valid` for the same input, context,
    surface and parts.
    """
    warnings: List[EngineWarning]
    """Advisories that do not affect `valid`, such as a deprecated concept."""

class ProcessResult(ValidateResult):
    """What process answers: everything validate answers, plus what an author needs to
    correct and finish the marking.

    Process is the author's call. A composer, a picker or an editor that helps someone
    write a marking calls it, often on every keystroke, and can send what was typed
    together with the facts already chosen. Beside the validate answer it carries:

    - the corrections that turn the text into canonical text, inside `recognition`;
    - what was read before repair, when repair changed it;
    - the fix paths, each a whole valid marking the engine has proven;
    - the outputs the request named in `outputs`, and only those;
    - the options for the categories the request named in `suggestFor`, only when it
      named some.

    The step-by-step trace of how the engine got here is not part of it. That is what
    explain answers, from the same request.
    """

    condition_results: Optional[List[Optional[StrictBool]]] = Field(default=None, alias='conditionResults')
    """Results in evaluateConditions order. Null means the available evidence cannot settle
    the condition.
    """
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """The ways to make the resulting value valid, computed from that value after applied
    changes, each a whole marking the engine has read back and found valid before
    offering it. Empty when the marking is valid, or when no change the engine could
    prove would make it so.

    A request's `parts` go back in with each fix, as the caller will send them, so they
    are read again in the fix's whole and the fix is judged with them: every part that
    read as a valid part marking in the call still does, and the fix covers every part
    that does. A part that did not read as a valid part marking in the call is one no
    fix to the whole can mend, so it does not keep a fix from being offered, and it may
    still fail beside the fix.

    Proofs spend the call's work budget like the rest of the call. A call that reaches
    the deployment's work ceiling while proving is refused with `WORK_LIMIT`, never
    answered with a shorter list.
    """
    renders: Dict[str, Dict[str, Any]]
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
    output format and surface.

    Computed only when asked. Present when the request named `suggestFor`, with one
    entry per category named; absent otherwise. It is how a composer keystroke gets the
    reading and the next picker's options in one round trip instead of two.
    """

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
    `validate`, `render`, `aggregate` or `context`. An open string.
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

    constraint_id: str = Field(alias='constraintId')
    """The id of the constraint that failed."""
    message: str
    """What is wrong, in words."""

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

    entries: List[TraceEntry]
    """Every step the pipeline took, in the order it took them."""
    explanations: Optional[List[AggregateExplanation]] = None
    """How the supplied `parts` combined for comparison with the whole. Omitted when the
    engine made no rollup decisions for those parts.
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

class Suggestion(_WireModel):
    """A concept offered to the user in the suggest UI, with label, description, group, and
    current selection state.

    Returned in `SuggestResult.suggestions`. `selected: true` means the concept is
    already in the current marking; clicking it again removes it. `order` controls
    display position within the group. `views` carries all render-format representations
    so the UI can switch formats without a second query. `source` distinguishes concepts
    from parsing the input (`'parse'`), preset shortcuts (`'preset'`), or alias matches
    (`'alias'`).
    """

    category_id: str = Field(alias='categoryId')
    """The category the concept belongs to."""
    concept_id: str = Field(alias='conceptId')
    """The id of the suggested concept."""
    depth: Optional[int] = None
    """Zero-based indentation level in the returned browse order. Omitted when the result
    supplies no hierarchy for the suggestion.
    """
    description: str
    """Secondary label (longer name or alternate view)."""
    gated: Optional[StrictBool] = None
    """True when this concept matches the active filter but is currently gated by the
    scheme's rules (a rule prerequisite is unmet, or a constraint forbids it). Gated
    suggestions are surfaced as non-selectable, explanatory rows so the user can see why
    the concept is unavailable. Only populated when the caller passes `includeGated:
    true` and a filter is active.
    """
    group: str
    """Category label for UI grouping."""
    label: str
    """Primary display label in the current render format."""
    name: str
    """Human-readable concept name."""
    order: int
    """The concept's authored position."""
    requires: Optional[List[str]] = None
    """When `gated` is true, the unmet prerequisite concept ids that would unlock this
    concept. Empty array when the concept is gated by a constraint with no specific
    prerequisite (e.g. mutual exclusion).
    """
    requires_display: Optional[List[str]] = Field(default=None, alias='requiresDisplay')
    """Resolved operational display (rendered marking view) for each id in `requires`,
    index-aligned, so the unlock row can read "add X first" with the marking rather than
    the raw id. `requires` stays as the machine keys.
    """
    selected: StrictBool
    """True if this concept is already in the current marking."""
    source: Optional[Union[Literal['parse', 'preset', 'alias'], str]] = None
    """`preset` on a row that offers a label preset, whose `conceptId` is `preset:`
    followed by the preset id. A concept row leaves it unset.
    """
    views: Dict[str, str]
    """All views for this concept."""

class AggregateResult(_WireModel):
    """Output of SchemeEngine.aggregate(): the combined marking produced from several input
    markings, always a whole. By design aggregate always produces the proper rollup:
    fixes are applied, never proposed. Every field it shares with `ValidateResult` means
    what it means there, `valid` included. It differs in that:

    - There is no `inputWasValid` (input is N markings, not a single string)
    - `proposedFixes` is always empty (aggregate applies what it can)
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
    """Decisions that produced the combined marking, in execution order."""
    notices: List[Notice]
    """The notices the scheme attaches to the concepts in `assertions`, collected the same
    way `SchemeEngine.collectNotices()` collects them. Always present, empty when the
    aggregate carries none, so a consumer can read the field without checking that it
    exists.
    """
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """Always empty: aggregate applies every fix it can."""
    rendered: str
    """The combined marking, written in the output format."""
    valid: StrictBool
    """True when the combined marking stands once settled, as `ValidateResult.valid`
    defines it.
    """
    warnings: List[EngineWarning]
    """Advisory signals about the combined marking."""

class DiffResult(_WireModel):
    """Comparison of two assertion sets: which assertions were added, removed, or shared.
    """

    added: List[Assertion]
    """Assertions in the second marking and not the first."""
    common: List[Assertion]
    """Assertions in both markings, as the first marking holds them. Concept and category
    decide sameness; confidence, source and value are not compared.
    """
    removed: List[Assertion]
    """Assertions in the first marking and not the second."""

class ScanMatch(_WireModel):
    """A single marking found during a scheme scan of free text.

    One entry of `ScanOutcome.results` per detected marking occurrence in the document.
    `start`/`end` are offsets in UTF-16 code units in the input text, suitable for
    overlaying highlights in a rich-text editor. `result` carries what validate answers
    for the marking, so its facts and validity are available without a second call.
    `wrapped` is `true` when the marking was found inside an `embeddedMarkingStyle`
    wrapper pattern (e.g., a marking in parentheses).
    """

    end: int
    """End position in the (possibly stripped) input text"""
    inner: Optional[str] = None
    """The marking text inside the wrapper: the capture group of the scheme's
    `embeddedMarking` pattern. Present only when `wrapped` is true. Consumers that need
    to re-process the marking must use this rather than stripping delimiters from
    `marking`, because the wrapper shape is scheme-declared and is not always a pair of
    parentheses.
    """
    marking: str
    """The matched marking string (as found in the document)"""
    proposed_fixes: Optional[List[Fix]] = Field(default=None, alias='proposedFixes')
    """A verified correction to a spelling or a missing separator for this occurrence, when
    available. The original text, validation and offsets still describe the input. For a
    wrapped mark, the replacement applies to its inner text.
    """
    result: ValidateResult
    """What validate answers for this marking, read where it was found and in the role
    `role` names. A single value occupying the entire input can be reported as an
    invalid whole when it has a verified correction. A line within a longer document
    needs independent evidence of a marking. Automatic discovery distinguishes a part
    from an ordered list label, a match confined to an unrelated surface, or an optional
    word with no evidence of the required opening field.
    """
    role: Union[Literal['whole', 'part'], str]
    """Scheme-resolved structural role of this marking: `'whole'` (a document-wide marking:
    a page-top marking, a TLP document tag) or `'part'` (a per-region marking: a
    paragraph mark, a segment, a tag).

    A marking found inside a wrapper is a part, because a scheme that declares a wrapper
    has said that is how a part is written. Otherwise, for a scheme that declares
    `render.surfaces`, it is the role recognition decides for it, the one
    `result.recognition.role` reports, and for a scheme without them, the role the
    scheme's `contextFormats` give the format it was read in. A marking with neither is
    a whole. Consumers should prefer `role` over `wrapped`, which only reflects wrapper
    syntax and not the scheme's whole/part intent.
    """
    start: int
    """Start position in the (possibly stripped) input text"""
    type: str
    """The output this marking is written in when the scan names no output format:
    `result.rendered` is written in it.

    Without `render.surfaces`, the format id that read it, or when no single format read
    it, the scheme's default output, the `defaultRenderFormat` its metadata reports.
    With them, the view it was read as, the address `result.recognition.inputFormat`
    reports, when the form it was read in is one that view writes: its `format` or a
    case's format. A marking read in one form that carries more than one surface, such
    as an attribute list, is read as no one view; when the views that name that form all
    write it under one view id, it is written in them, and its type is that bare view
    id, the output format that writes each surface in its view by that id. Any other
    marking, one read in a form its view is only read in or read as no one view, is
    written in the default for its `role`, the `defaultWholeRenderFormat` or
    `defaultPartRenderFormat` its metadata reports, and that default is its type.
    """
    wrapped: StrictBool
    """Whether the marking was found inside a wrapper pattern (e.g., parentheses)"""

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

class UnreadMark(_WireModel):
    """A wrapped mark a scan found but could not read.

    The scheme's embedded pattern located this text. The part reader found evidence of
    an attempted marking, such as a partial read or a suggested correction, but the scan
    could not return a marking in `ScanOutcome.results`. A wrapper or its position alone
    supplies no such evidence. `start`/`end` are offsets in UTF-16 code units in the
    input text, as on `ScanResult`.
    """

    text: str
    """The wrapped text as found in the document, wrapper included."""
    start: int
    """Start position in the input text"""
    end: int
    """End position in the input text"""
    inner: str
    """The text inside the wrapper: the capture group of the scheme's `embeddedMarking`
    pattern.
    """
    proposed_fixes: Optional[List[Fix]] = Field(default=None, alias='proposedFixes')
    """A verified correction to a spelling or a missing separator in the inner marking,
    when available. Preserve the scheme's wrapper. The attempted marking remains unread.
    """
    leading: StrictBool
    """Whether the mark stands where a part mark goes: at the start of its paragraph. Both
    of these hold for a leading mark.

    Its line starts a paragraph. The line starts at the beginning of the text or just
    after the last line feed before `start`. It starts a paragraph when it is the first
    line, when the line before it is blank or ends in `.`, `!`, `?`, `:` or `;`, or when
    the line before it holds nothing but a marking read in the whole role, such as a
    banner. A line following one that opens with a recognized part (optionally after
    outline labels) also starts a paragraph.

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

class ScanResponseBody(_WireModel):
    """What a scan answers on the wire.

    An object rather than a bare array, because an array alone cannot tell a document
    that held no marking from a scan that stopped before the end of it. Both come back
    as zero entries, and the two mean opposite things to whoever decides what happens to
    the document next.
    """

    results: List[ScanMatch]
    """The markings the scan found, in document order."""
    unread: List[UnreadMark]
    """Failed part marking reads with recognition evidence, in document order. Delimiters
    alone do not qualify. Text beyond a stopped scan is absent.
    """
    limits: ScanLimits
    """How far the scan got, and what stopped it."""

class AccessRuleResult(_WireModel):
    """Result of evaluating a single qualified access rule entry."""

    activation: AccessRuleActivation
    """Machine-readable activation basis."""
    comparisons: List[AccessComparisonResult]
    """Machine-readable comparisons evaluated by the rule."""
    granted: StrictBool
    """Whether this rule passed."""
    modernized_from: Optional[List[Dict[str, Any]]] = Field(default=None, alias='modernizedFrom')
    """Deprecated-to-current concept substitutions that processing applied to the data
    before this rule was evaluated.

    Present only when the data carried a deprecated concept. It completes the
    explanation of the decision: the marking the document bears, the current concept it
    resolved to, and the comparison this rule actually made. A consumer showing why
    access was granted or denied should surface it, so the verdict is never reported
    against a concept the reader never saw.
    """
    name: str
    """Rule name from the access policy (for display)."""
    reason: Optional[str] = None
    """Denial reason from the rule definition or generated explanation."""
    rule: RuleReference
    """Qualified rule identity and semantic digest."""
    rule_index: int = Field(alias='ruleIndex')
    """Zero-based index of the rule in the access policy's evaluated rules."""
    skipped: StrictBool
    """Whether the rule was skipped because its activation did not match."""

class AccessDecision(_WireModel):
    """Overall access decision with per-rule breakdown.

    Returned by `AccessEngineAdapter.check()`. `granted` is `true` only when every
    non-skipped rule granted access. Inspect `rules` to surface per-category denial
    reasons in an authorization UI: each `AccessRuleResult` carries a human-readable
    `reason` field. A check that reaches its work ceiling is refused rather than
    answered, so `granted: false` always means a rule denied.
    """

    granted: StrictBool
    """True when every rule that was not skipped granted access."""
    rules: List[AccessRuleResult]
    """One result per rule in the policy, in policy order."""
    warnings: List[EngineWarning]
    """Warnings from preparing and evaluating the target, including automatic changes.
    Present on granted and denied decisions; empty when none apply.
    """

class GuideRule(_WireModel):
    """A rule in a marking guide: a data-element description with an outcome that
    contributes to the aggregate marking when activated.

    Rules are presented as checkboxes in the UI. `keywords` enables keyword-search
    filtering; `match` enables text-scan detection (e.g., finding IPv4 addresses in a
    document body). `outcome.rendered` or `outcome.concepts` provides the marking
    contribution. Rules with `when` are computed; they auto-activate based on sibling
    rule selection state and do not appear as user-visible checkboxes.

    This is the named runtime/read-result shape. A guide document authors its rules as
    `GuideRuleDoc` entries in `guide.rules`.
    """

    category: Optional[str] = None
    """Guide category ID for grouping in the UI."""
    description: Optional[str] = None
    """Description of the data element this rule covers."""
    duration: Optional[Dict[str, Any]] = None
    """How long the rule's outcome lasts, as the guide states it."""
    id: str
    """Unique identifier within the guide."""
    keywords: List[str] = Field(default_factory=list)
    """Searchable terms for literal keyword filtering (absent on computed rules)."""
    match: Optional[List[Dict[str, Any]]] = None
    """Named pattern matchers for content evaluation. Each entry is a `MatchNode`: a leaf
    spec referencing a built-in matcher (e.g. `{ type: 'ipv4' }`) or a custom regex (`{
    type: 'regex', pattern: '...' }`), or a combinator node (`any` / `all` / `not` /
    `near` / `context` / `validate`) composed over child nodes. When content is
    evaluated, both `keywords` and `match` are checked.
    """
    name: str
    """Human-readable display name."""
    outcome: Dict[str, Any]
    """What this rule contributes when active. At least one of rendered or concepts must be
    set.
    """
    overrides: Optional[List[str]] = None
    """Rule IDs whose outcomes this rule replaces when active. When omitted (default), this
    rule's outcome is additive: it contributes alongside the rules it depends on.
    """
    rationale: Optional[str] = None
    """Explanation of why this outcome applies."""
    reference: Optional[str] = None
    """The rule's own reference in its guide, such as an item number. Shown with the
    guide's name when the rule may apply.
    """
    when: Optional[Union[str, List[str], Dict[str, Any]]] = None
    """When present, the rule is computed: it activates when this block holds over the
    rules the user selected, and it is not offered as a checkbox.
    """

class GuideScanSpan(_WireModel):
    """A span, by offsets into the scanned text, where a guide rule keyword or pattern
    matched.
    """

    end: int
    """Offset in the scanned text just past the end of the match, in UTF-16 code units.
    """
    keyword: str
    """The keyword that matched, or the label of the matcher that did."""
    start: int
    """Offset in the scanned text where the match starts, in UTF-16 code units."""

class GuideScanResult(_WireModel):
    """A guide rule matched by text scanning, with every span where the rule's keywords or
    matchers fired. Returned by the engine's `scanGuides` and the standalone
    `scanTextForRules` / `scanMultipleGuides` helpers.

    Parallels the scheme-side scan result: one entry per rule hit, with offsets into the
    scanned text.
    """

    guide_id: str = Field(alias='guideId')
    """The id of the guide the rule belongs to. Rule ids are unique only within a guide, so
    a selection built from this hit names this guide.
    """
    matched_keywords: List[str] = Field(alias='matchedKeywords')
    """Each keyword or matcher label that fired, once each."""
    rule: GuideRule
    """The guide rule that matched."""
    spans: List[GuideScanSpan]
    """Every place in the text where the rule fired, in the order found."""

class GuideBreakdownEntry(_WireModel):
    """Per-rule breakdown in a guide evaluation result."""

    rule: RuleReference
    """Qualified rule whose outcome was evaluated."""
    outcome: Dict[str, Any]
    """Rule outcome evaluated by the guide engine."""
    is_computed: StrictBool = Field(alias='isComputed')
    """Whether the rule was activated from other guide facts."""
    was_overridden: StrictBool = Field(alias='wasOverridden')
    """Whether an active rule replaced this rule's outcome."""
    overridden_by: Optional[RuleReference] = Field(default=None, alias='overriddenBy')
    """Qualified overriding rule when this outcome was replaced."""

class EvaluationResult(_WireModel):
    """Output of GuideEngine.evaluate(): the aggregate marking produced by evaluating a set
    of selected guide rules. Parallels SchemeEngine.process() on the scheme side.
    """

    active_computed_rules: List[GuideRule] = Field(alias='activeComputedRules')
    """The computed rules whose `when` condition the selection satisfied."""
    aggregated_marking: str = Field(alias='aggregatedMarking')
    """The effective markings rolled up into one marking by the target scheme. Empty when
    no rule contributed, or when the result spans more than one target scheme, in which
    case `aggregatedMarkings` holds one per scheme.
    """
    aggregated_markings: Optional[Dict[str, str]] = Field(default=None, alias='aggregatedMarkings')
    """Aggregated output keyed by target scheme id. Present when guide evaluation routed
    through more than one target scheme.
    """
    breakdown: List[GuideBreakdownEntry]
    """One entry per evaluated rule: for each guide, its selected rules, then its computed
    rules.
    """
    contributing_breakdown: List[GuideBreakdownEntry] = Field(alias='contributingBreakdown')
    """Subset of `breakdown` that actually contributed to `aggregatedMarking` (i.e.
    `breakdown.filter(b => !b.wasOverridden)`). Precomputed so UI layers stop
    re-filtering the full breakdown.
    """
    effective_markings: List[str] = Field(alias='effectiveMarkings')
    """The marking each contributing rule's outcome resolves to. Overridden rules
    contribute none. In the detail of a guide compiled result, each is written as the
    marking's own text, as `aggregatedMarking` is there.
    """
    explanations: Optional[List[AggregateExplanation]] = None
    """Decisions that combined the contributing rules' markings, in execution order within
    each target scheme. In a compiled result, the decisions appear on the compiled
    result itself.
    """
    guide_id: Optional[str] = Field(default=None, alias='guideId')
    """The id of the guide evaluated. Absent when the result combines several guides."""
    selected_rules: List[GuideRule] = Field(alias='selectedRules')
    """The selected rules that were evaluated. Rules with a `when` condition are computed,
    not selected, and are not listed here.
    """

class CoverageReport(_WireModel):
    """Result of a coverage check. The engine is given a list of child markings and a
    single parent marking, aggregates the children in the scheme's format, then compares
    the parent with the children category by category.

    A parent can fail to cover its children in two ways, and each has its own field.
    `missing` is what the children need that the parent does not carry. `excess` is what
    the parent carries that the children do not account for. A caller tells "add this"
    from "remove this" by which field a concept is in, not by reading error text.

    How a category is judged comes from how the scheme rolls it up. A category that a
    rollup pipeline names is judged as a `pipeline` category, whatever rollup it
    declares. Every other category is judged by the rollup it declares.

    In a `union` category the parent must carry every value the children roll up to, and
    anything it lacks is missing. A value no child carries is allowed on the parent and
    is not excess.

    In an `intersection` category the parent may carry only values every child allows,
    and anything else it carries is excess. A shorter list, or none, is allowed and is
    not missing.

    In a `max` or `min` category the children roll up to one value, ordered by rank. The
    parent must sit at or above that value for `max`, and at or below it for `min`. A
    parent anywhere else is reported once, under `missing`, and never under `excess`.
    The value reported is the children's own value.

    In a `pipeline` category the parent covers when rolling it up with the children
    leaves it unchanged. This relies on the pipeline leaving a parent rolled up on its
    own unchanged, which the scheme author has to make true.

    The findings in `pipeline` categories are worked out for all the categories one
    pipeline names together. First they are narrowed to what the children roll up to on
    their own: a value the rollup of parent and children adds is missing only when the
    children's own rollup carries it, and a parent value that rollup drops is excess
    only when the children's own rollup does not carry it. The narrowed findings are
    then tested by acting on every finding of the report: the excess is taken out of the
    parent and the missing is put in, replacing what a single-value category held. They
    are reported only when that gives a parent that is valid under the scheme's rules
    and covers the children in every category, judged against the children's rollup.
    Otherwise, and whenever narrowing would leave nothing, the findings are not
    narrowed: every value the rollup of parent and children adds is missing, and every
    parent value it drops is excess, including one the children carry. Pipelines are
    decided one at a time, in the order the scheme lists them. Each is judged with the
    findings already decided for the pipelines before it and the full findings for those
    after it.

    In a `first` category the children roll up to one value and the rollup has no
    restrictive direction, so the parent must state that value. A parent that states a
    different one is reported once, under `missing`, as the value it should state, and
    never under `excess`. In such a category that holds several values, values the
    parent states beyond the picked one are not reported.

    In a category where the scheme has an `expand_group` rule, a parent that carries
    every member a group declares in that category states the group, and the group is
    not missing from it. This does not apply to a category whose rollup has no
    restrictive direction (`first`), where the parent must state what the children roll
    up to as it is.

    In a `union` or `pipeline` category the scheme marks as a hierarchy root, a parent
    value ranked at or above a needed value also covers it.

    With no non-empty children, a valid parent is covered and both lists are empty.

    `rendered` is the aggregate of the children rendered in the requested format; the UI
    can display it directly as the computed rollup without a separate aggregate()
    round-trip.
    """

    explanations: Optional[List[AggregateExplanation]] = None
    """Decisions that produced the children's rollup in `rendered`, in execution order.
    """
    covered: StrictBool
    """Whether the parent covers the children. True when `missing` and `excess` are both
    empty and no rollup was refused. False otherwise; `missing`, `excess` and `refusals`
    together say why.
    """
    missing: List[Assertion]
    """Concepts the children need that the parent does not carry, judged per category as
    described on this type. In a `pipeline` category whose findings are not narrowed,
    this can include a value the pipeline itself adds when it rolls the parent up with
    the children. Empty when the parent lacks nothing.
    """
    missing_labels: List[str] = Field(alias='missingLabels')
    """Display labels for the concepts in `missing`, for showing to a person. A label
    appears once even when several concepts display the same way, so the list can be
    shorter than `missing` and is not aligned with it by position. Where the operation
    takes an output format, labels are spelled in it. Empty when `missing` is empty.
    """
    excess: List[Assertion]
    """Concepts the parent carries that the children do not account for, judged per
    category as described on this type. In a `pipeline` category whose findings are not
    narrowed it means every parent value the rollup of parent and children drops, which
    can include values the children carry. Everywhere else it means values the children
    do not allow.

    Concepts appear as the author wrote them. When a written value brought others with
    it, such as a group that stands for its members, only the written value is listed,
    not the members. In a category where nothing in excess was written by the author,
    every excess value is listed. `excess` is empty only when the parent carries nothing
    the children do not account for.
    """
    excess_labels: List[str] = Field(alias='excessLabels')
    """Display labels for the concepts in `excess`, for showing to a person. A label
    appears once even when several concepts display the same way, so the list can be
    shorter than `excess` and is not aligned with it by position. Where the operation
    takes an output format, labels are spelled in it. Empty when `excess` is empty.
    """
    rendered: str
    """The children's aggregate, written in the requested format, so a UI can show the
    computed rollup without a separate aggregate call. Empty when there are no child
    markings.
    """
    refusals: Optional[List[ValidationError]] = None
    """What the scheme said when it refused a rollup this check computed, in the scheme's
    own words: the children rolled up together, or the parent rolled up with them.

    Markings that are each valid can still combine into a state the scheme does not
    allow, and that is a defect in the document rather than in the request: it is the
    answer a coverage check exists to give, so it is reported here instead of raised.
    Absent when no rollup was refused. Missing and excess concepts are never reported
    here; they have their own fields.

    Each entry names the constraint and carries the message the rule wrote, which is
    where the contributing markings are named.
    """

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
    definition: Optional[str] = None
    """What the concept means, as the scheme defines it."""
    guidance: Optional[str] = None
    """How to apply the concept, as the scheme advises."""
    rules: Optional[List[str]] = None
    """The scheme's rules that involve the concept, each as a sentence."""
    lines: List[str]
    """Pre-formatted lines for tooltip display (header, description, guidance, rules).
    """

class Notice(_WireModel):
    """A notice that was resolved and collected for a specific concept in a processed
    marking. Notices originate from the concept's `documentation.notices` definitions
    and may be conditional (only fire when another concept is simultaneously asserted)
    or unconditional.

    Returned by `SchemeEngine.collectNotices()`, and carried on every result that
    describes a marking, so reading the notices for a processed marking does not take a
    second call. The `required` flag indicates whether the notice represents a mandatory
    acknowledgment the UI must surface before the user can submit the marking.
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
    """The notice's own `ConceptNotice.views`, carried through unchanged.

    A host that emits a notice into a structured form needs the value the form's own
    vocabulary registers it under, and it has the collected notice rather than the
    concept it came from. Absent when the notice declares no registration at all.
    """

class SuggestResult(_WireModel):
    """What suggest answers: the concepts a picker may offer, and nothing about the marking
    itself.

    How the current marking reads and whether it stands are what validate and process
    answer, and suggest does not repeat them. A caller that wants both in one round trip
    asks process for them with `suggestFor`.
    """

    suggestions: List[Suggestion]
    """The concepts on offer, in display order."""
    warnings: List[EngineWarning]
    """Advisories raised while building the options, such as a concept source that could
    not answer in full. Empty when there were none. Advisories about the marking itself
    belong to validate and process.
    """

class AccessRuleDescription(_WireModel):
    """Human-readable description of a single access rule.

    Returned by `AccessEngineAdapter.describeAllAccessRules`. Tooling (LLM agents, UI
    tooltips) can render `requirementText` directly or walk `attributesNeeded` to know
    which `userAttributes` values a caller has to provide.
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
    """Optional policy-authored description."""
    requirement_text: str = Field(alias='requirementText')
    """Human-readable requirement expression."""
    when_text: Optional[str] = Field(default=None, alias='whenText')
    """Human-readable activation expression."""
    attributes_needed: List[str] = Field(alias='attributesNeeded')
    """Subject or context paths required to evaluate the rule."""
    depends_on: List[RuleReference] = Field(alias='dependsOn')
    """Qualified rules this rule depends on."""
    overrides: List[RuleReference]
    """Qualified rules this rule overrides."""

class AccessRequirementsDescription(_WireModel):
    """Aggregated immutable-policy requirements for a trusted target."""

    marking: Optional[str] = None
    """Normalized marking when the caller supplied or derived one."""
    assertions: List[Assertion]
    """Normalized effective target assertions, listed in print order: the order `marking`
    places each concept; a concept it leaves out appears where it would print.
    """
    assertion_displays: List[str] = Field(alias='assertionDisplays')
    """Resolved operational display (rendered marking view) for each entry in `assertions`,
    index-aligned. A consumer that instantiates `requirementText` against the target
    assertions substitutes this rather than the raw concept id, so the requirement
    renders the concept's marking token instead of its internal id. `assertions` keeps
    the machine `conceptId` keys.
    """
    access: ArtifactReference
    """Access artifact whose policy was described."""
    scheme: ArtifactReference
    """Scheme artifact used to normalize the target."""
    applied_rules: List[RuleReference] = Field(alias='appliedRules')
    """Qualified rules activated by the trusted target."""
    rules: List[AccessRuleDescription]
    """Per-rule immutable-policy descriptions."""
    combined_requirement_text: str = Field(alias='combinedRequirementText')
    """Combined human-readable requirement expression."""
    combined_attributes_needed: List[str] = Field(alias='combinedAttributesNeeded')
    """Union of subject and context paths needed to evaluate the target."""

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
    """For group concepts: the member concept IDs."""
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
    notices: Optional[List[Dict[str, Any]]] = None
    """Regulatory or policy notices shown with this concept."""
    rules_referencing: Optional[List[str]] = Field(default=None, alias='rulesReferencing')
    """Human-readable summary of rules that reference this concept. Set by
    `buildSchemeView`; absent from `getConceptsInCategory`.
    """
    text_input: Optional[Dict[str, Any]] = Field(default=None, alias='textInput')
    """Text-input configuration for free-text concepts."""

class StructuralViewCategory(_WireModel):
    """StructuralViewCategory wire model."""

    id: str
    """The category id."""
    label: str
    """The category's display label."""
    items: List[Dict[str, Any]]
    """The category's concepts, in declared order."""

class StructuralView(_WireModel):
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
    categories: List[StructuralViewCategory]
    """The scheme's categories in declared order, each with the concepts that belong to it.
    A category with no concepts is left out.
    """
    uncategorized: List[Dict[str, Any]]
    """Concepts that belong to none of the scheme's loaded categories. Usually empty."""
    vocabulary: Optional[Dict[str, Term]] = None
    """Display-term overrides the scheme declares, unresolved."""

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
    recognition: Dict[str, Any]
    """What recognition made of the marking, as `ValidateResult.recognition`."""
    valid: StrictBool
    """Whether the marking stands once settled, as `ValidateResult.valid`."""
    input_was_valid: StrictBool = Field(alias='inputWasValid')
    """Whether the marking needed no change as written, as `ValidateResult.inputWasValid`.
    """
    errors: List[ValidationError]
    """What the scheme's rules find wrong with the settled marking."""
    proposed_fixes: List[Fix] = Field(alias='proposedFixes')
    """The ways to make the marking valid, each a whole marking the engine has read back
    and found valid, as `ProcessResult.proposedFixes`. An audit offers them because its
    caller is usually the author about to fix the document.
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

class DocumentWholeSurface(_WireModel):
    """One surface of a whole marking at its original position in the document."""

    surface: str
    """Scheme surface id."""
    marking: str
    """Text of this surface as written."""
    start: int
    """Zero-based inclusive UTF-8 byte offset."""
    end: int
    """Zero-based exclusive UTF-8 byte offset."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Offset encoding of the accepted document."""

class AuditWhole(_WireModel):
    """One authored document-wide marking occurrence."""

    surfaces: Optional[List[DocumentWholeSurface]] = None
    """Separately located surfaces associated with this occurrence. Each has its own byte
    range in the original document. Omitted when empty.
    """
    marking: str
    """The whole marking as the document writes it."""
    start: int
    """Zero-based inclusive UTF-8 byte offset."""
    end: int
    """Zero-based exclusive UTF-8 byte offset."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Frozen byte-offset encoding."""

class UnmarkedSpan(_WireModel):
    """A document range not governed by an authored marking: the text one part marking
    would govern.
    """

    scope_id: str = Field(alias='scopeId')
    """`unmarked-` followed by the span's one-based position among the unmarked spans.
    Guide results for the span carry the same id.
    """
    start: int
    """Zero-based inclusive offset in the accepted document."""
    end: int
    """Zero-based exclusive offset in the accepted document."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Frozen byte-offset encoding."""
    text: Optional[str] = None
    """Authored text, omitted outside the full response profile."""

class AuditPart(_WireModel):
    """One authored part marking, the region it governs, and how it was judged, facts
    included.
    """

    marking: str
    """The part marking as the document writes it."""
    text: Optional[str] = None
    """The text the part marking governs. Omitted outside the full response profile."""
    start: int
    """Zero-based inclusive UTF-8 byte offset."""
    end: int
    """Zero-based exclusive UTF-8 byte offset."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Frozen byte-offset encoding."""
    scope_id: str = Field(alias='scopeId')
    """The scope id the part is evaluated under, `part-` followed by its one-based position
    in the document. Guide results for the part carry the same id.
    """
    validation: MarkingValidation
    """How the part marking was judged, with the facts it states."""

class Term(_WireModel):
    """A singular/plural display-word pair."""

    singular: Optional[str] = None
    """The word for one, such as `rule`."""
    plural: Optional[str] = None
    """The word for more than one, such as `rules`."""

class ReferenceSurfaceLabel(_WireModel):
    """Resolved display label for an artifact's reference-surface chrome noun: the name its
    own reference component wears (a scheme's Handbook, a guide's Guidebook, an access
    policy's Access Handbook). Always fully populated: an artifact that declares no
    override resolves to the engine's generic noun for that surface, using the same
    singular/plural `Term` contract as the artifact vocabulary. Kept as its own type
    because this is an already-resolved reference-surface value rather than the complete
    author-facing vocabulary.
    """

    singular: str
    """The noun for one, such as `Handbook`."""
    plural: str
    """The noun for more than one, such as `Handbooks`."""

class MarkingColorRule(_WireModel):
    """Ordered scheme-default or host display-color override."""

    when: Optional[Union[str, List[str], Dict[str, Any]]] = None
    """Assertion-set condition. Omit only on the final rule to create the standard
    unconditional/anything-else fallback.
    """
    color: ConceptColor
    """Complete background/text pair to use when the condition matches."""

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
    color_rules: Optional[List[MarkingColorRule]] = Field(default=None, alias='colorRules')
    """Ordered rule-driven color outcomes, when rule mode is used."""
    role_aware: Optional[StrictBool] = Field(default=None, alias='roleAware')
    """Whether a part is read with its whole (`part.read_with_whole`). Omitted or false for
    a scheme without parts.
    """
    has_parts: StrictBool = Field(alias='hasParts')
    """Whether the scheme declares parts. False: nothing is read as a part, no part is
    required, and a request that names the part role is refused.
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
    context_formats: Optional[Dict[str, List[str]]] = Field(default=None, alias='contextFormats')
    """Render format IDs grouped by role. For a scheme without `render.surfaces`,
    `whole.read_in` and `part.read_in`, which the scanner reads a marking's role from.
    For a scheme with them, the scanner takes the role from the view a marking was read
    as, and these lists are derived from the views for a caller that picks a format per
    role: each role lists the forms of the views that state it, `format`, case formats
    and `also_read_in` in that order, surfaces and views in declared order and each
    format once.
    """
    embedded_marking: Optional[List[Dict[str, Any]]] = Field(default=None, alias='embeddedMarking')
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
    default_render_format: Optional[str] = Field(default=None, alias='defaultRenderFormat')
    """Render format applied when a call names none. A remote adapter has no way to derive
    this from the formats sub-resource: format declaration order is not default order,
    so a client that guesses the first entry renders in the wrong format whenever the
    two differ.

    Omitted when the scheme names no default. A client may then fall back to the first
    declared format, which is the same rule the engine applies, so both adapters render
    such a scheme the same way. The field is not a place to encode that absence:
    `default` is an ordinary format id, and a scheme declaring one would be
    indistinguishable from a scheme naming nothing.

    For a scheme that declares `render.surfaces`, this is the `surface/view` address of
    the view the default scope's surface writes a marking with no role in, which is its
    default for a whole.
    """
    default_part_render_format: Optional[str] = Field(default=None, alias='defaultPartRenderFormat')
    """Present only for a scheme that declares `render.surfaces` and has parts: the output
    address a part marking is written in by default. It is the `surface/view` of the
    default scope's surface's default for a part, from that surface's `default`, and
    does not depend on `contextFormats`, which lists the formats each role is read in.
    """
    default_whole_render_format: Optional[str] = Field(default=None, alias='defaultWholeRenderFormat')
    """Present only for a scheme that declares `render.surfaces`: the output address a
    whole marking is written in by default, the default scope's surface's default for a
    whole, resolved the same way `defaultPartRenderFormat` is for a part.
    """

class CategoryView(_WireModel):
    """Resolved view of a scheme category, suitable for display and selection UIs.

    Returned by `SchemeEngineAdapter.listCategories()`. Field names mirror the YAML
    `CategoryDoc` shape so consumers reading the source YAML and calling the API see
    identical names.
    """

    id: str
    """Unique category identifier."""
    label: str
    """Resolved human-readable label (always a plain string)."""
    required: Optional[StrictBool] = None
    """Whether this category requires a concept on its own validation surface."""
    single: Optional[StrictBool] = None
    """Whether only one concept can be selected in this category."""
    rollup: Any
    """Rollup operator used when aggregating multiple markings."""
    sort: Optional[Union[str, List[str]]] = None
    """Sort order for concepts within this category."""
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
    default_concept: Optional[Union[str, Dict[str, Any]]] = Field(default=None, alias='defaultConcept')
    """Concept ID to assert automatically when no selection exists in this category. With
    `single: true`, this provides a default level. Mirrors the scheme's
    `default_concept` for the category.
    """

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
    describe views; a view's forms are not entries of their own, and `contextFormats`
    lists them by role.
    """
    surface: str
    """The semantic part of a marking this entry writes, a scheme scope id: the format's
    surface, or for a scheme with `render.surfaces`, the surface this output writes.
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
    scheme whose formats are its outputs, which has one default, `defaultRenderFormat`.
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
    category_tiers: Optional[Dict[str, List[Dict[str, Any]]]] = Field(default=None, alias='categoryTiers')
    """How a category's tiered concepts compose into one token, keyed by category id,
    outermost tier first.

    A concept of a lower tier does not stand beside the one it belongs to; it attaches
    to it, and what goes between them is the attachment rather than the category's own
    separator. A category absent from the map writes its values as plain values.

    The resolved `TierComposition` the scheme model already carries, not a second shape
    saying the same thing: what a surface needs here is what a field was authored with,
    and one representation is what keeps the two answers from drifting.
    """
    category_each: Optional[Dict[str, Dict[str, Any]]] = Field(default=None, alias='categoryEach')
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
    headers: Optional[List[Dict[str, Any]]] = None
    """Headings this format writes, paired with the lists they head."""
    syntax: Optional[Dict[str, Any]] = None
    """Encoding. Absent means plain text."""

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

class SchemeScope(_WireModel):
    """One scope a scheme declares, as the scopes resource lists it."""

    id: str
    """Scope identifier, referenced by `scopes` on concepts and categories."""
    label: str
    """Display label for the scope selector."""

class DocumentAuditReport(_WireModel):
    """Authored structural and analyst-determined guide audit of one document."""

    marking_requirements: Dict[str, Any] = Field(alias='markingRequirements')
    """Evaluated canonical marking requirements, independent of discovered evidence."""
    whole: Optional[str]
    """First authored whole with its associated surfaces combined, or null when absent.
    """
    wholes: List[AuditWhole]
    """Every authored document-wide marking occurrence."""
    whole_validation: Optional[MarkingValidation] = Field(alias='wholeValidation')
    """How the first authored whole was judged, as a whole that must cover the authored
    parts that read as markings, with the facts it states. Null when the document has no
    authored whole.
    """
    parts: List[AuditPart]
    """Authored part markings and their governed regions."""
    whole_covers_parts: Optional[CoverageReport] = Field(alias='wholeCoversParts')
    """Authored whole coverage of authored parts."""
    unmarked_spans: List[UnmarkedSpan] = Field(alias='unmarkedSpans')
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

class AssessmentLimitation(_WireModel):
    """Explains why an assessment dimension or conclusion is constrained."""

    code: str
    """Stable machine-readable limitation code."""
    scope: Optional[str] = None
    """Optional operation scope affected by the limitation."""
    reason: str
    """Human-readable explanation safe for the selected response profile."""

class ContentEvidenceSpan(_WireModel):
    """Evidence range in the exact accepted UTF-8 document bytes."""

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

class DocumentPassage(_WireModel):
    """The passage a finding was found in: one or more whole paragraphs holding the
    evidence. Findings of one rule whose passages overlap are one finding.
    """

    start: int
    """Zero-based inclusive UTF-8 byte offset."""
    end: int
    """Zero-based exclusive UTF-8 byte offset."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Frozen byte-offset encoding."""
    text: Optional[str] = None
    """The passage's text, present in the standard and full response profiles."""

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
    duration: Optional[Dict[str, Any]] = None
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
    scope_id: str = Field(alias='scopeId')
    """The scope id of the unit the finding is about: the part or unmarked span that holds
    all of its evidence, else `document`. A nomination whose evidence spans more than
    one unit belongs to `document`.
    """
    covered: StrictBool
    """Whether the authored marking of the finding's unit already meets what its rule calls
    for there. A covered finding is not a question; accepting it cites the rule.
    """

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
    or a tab, with 400 `INVALID_INPUT` and the detail `invalid-reason`. It sets no limit
    on its length beyond the deployment's request body limit.
    """
    proposal_origin: Optional[Annotated[Union[Literal['analyst-authored', 'agent-drafted', 'host-imported'], str], _KnownOnConstruction]] = Field(default=None, alias='proposalOrigin')
    """Optional provenance for how the decision proposal was drafted."""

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

class GuideDeterminationInput(_WireModel):
    """Set-semantic analyst input supplied to guide evaluation."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    findings: List[GuideFindingDetermination]
    """Decisions for lexical nominations."""
    manual_selections: List[ManualGuideSelectionInput] = Field(alias='manualSelections')
    """Qualified rules manually selected by the analyst."""

class GuideRuleSelection(_WireModel):
    """One selected rule, named by the guide that holds it.

    Guides in a Context are independent, so two of them may use the same rule id. A
    selection names the guide as well as the rule, and the two pairs are two rules.
    """

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    guide_id: str = Field(alias='guideId')
    """Id of the guide that holds the rule."""
    rule_id: str = Field(alias='ruleId')
    """Id of the rule within that guide."""

class GuideFactReference(_WireModel):
    """Joins assertion support to the guide fact that supplied its authority."""

    kind: Union[Literal['accepted-finding', 'manual-selection', 'projected-finding'], str]
    """Authority state of the referenced guide fact."""
    fact_id: str = Field(alias='factId')
    """Finding or manual-selection identifier."""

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

class GuideBasis(_WireModel):
    """One basis a marking rests on, and the rule that supplied it."""

    citation: str
    """The rule as a marking cites it: the guide's citation, then its word for a rule and
    the rule's reference when the rule has one.
    """
    rule: RuleReference
    """The rule the basis came from."""

class RenderedSurface(_WireModel):
    """One surface of a marking other than its default, with the facts it holds."""

    scope_id: str = Field(alias='scopeId')
    """The scope id of the surface."""
    label: str
    """The surface's display label."""
    rendered: str
    """The surface rendered in its default view."""
    valid: StrictBool
    """Whether the surface stands once settled: no entry of `errors` is an error, as
    `ValidateResult.valid` defines it. A surface that writes a category the scheme's
    `provenance.duration` records into is not valid while a duration limitation of the
    audit stands.
    """
    errors: List[ValidationError]
    """The errors about what the surface writes, chosen as `GuideCompiledResult.errors`
    describes, and, for each duration limitation that stands against a category it
    writes, an error with `constraintId` `_provenance.duration-not-recorded` whose
    message is the limitation's reason.
    """

class GuideComputedRule(_WireModel):
    """A computed rule a compilation activated, and the rules that activated it."""

    rule: RuleReference
    """The computed rule."""
    activated_by: List[RuleReference] = Field(alias='activatedBy')
    """The decided rules whose conditions activated it."""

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
    """Decisions that combined the contributing rules' markings, in execution order."""
    assertions: List[Assertion]
    """Effective compiled assertions, listed in print order as a validate result's are.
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
    warnings: List[EngineWarning]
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

class GuideUnitEvaluation(_WireModel):
    """Determined and projected compilation for one document unit."""

    scope_id: str = Field(alias='scopeId')
    """Opaque stable scope identifier."""
    start: int
    """Zero-based inclusive UTF-8 byte offset."""
    end: int
    """Zero-based exclusive UTF-8 byte offset."""
    offset_encoding: Literal['utf-8-bytes'] = Field(alias='offsetEncoding')
    """Frozen byte-offset encoding."""
    determined: Optional[GuideCompiledResult]
    """Compilation over accepted findings and manual selections."""
    projected: Optional[GuideCompiledResult]
    """Advisory compilation additionally assuming unresolved nominations."""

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

class GuideScopeCoverage(_WireModel):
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

    scope_id: str = Field(alias='scopeId')
    """Unit scope identifier."""
    determined_coverage: Optional[CoverageReport] = Field(alias='determinedCoverage')
    """Coverage against currently accepted/manual facts."""
    projected_coverage: Optional[CoverageReport] = Field(alias='projectedCoverage')
    """Advisory coverage assuming unresolved nominations are accepted."""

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
    unit_coverage: List[GuideScopeCoverage] = Field(alias='unitCoverage')
    """Determined/projected coverage for each evaluation unit."""
    determined_required_whole: Optional[GuideCompiledResult] = Field(alias='determinedRequiredWhole')
    """Whole-document requirement from accepted/manual facts."""
    projected_required_whole: Optional[GuideCompiledResult] = Field(alias='projectedRequiredWhole')
    """Advisory whole-document requirement including unresolved facts."""
    determined_whole_coverage: Optional[CoverageReport] = Field(alias='determinedWholeCoverage')
    """Authored whole coverage of the determined requirement, compared on the facts its own
    output writes, as `GuideScopeCoverage` describes. The whole is covered only when
    every occurrence of it meets the requirement. Null in two cases: there is no
    determined requirement, or there is one and an authored whole cannot be read, so it
    cannot be compared with the compiled marking. A client tells them apart by
    `determinedRequiredWhole`, which is null in the first case, and by `status`, which
    is `not-evaluated` in the second.
    """
    projected_whole_coverage: Optional[CoverageReport] = Field(alias='projectedWholeCoverage')
    """Authored whole coverage of the projected requirement, compared as
    `determinedWholeCoverage` is. Null in the same two cases, judged against
    `projectedRequiredWhole`.
    """

class GuideActor(_ClosedOnConstruction):
    """The person the host identified as applying guidance. The host takes it from its
    sign-in; it is never typed into the document. The runtime does not verify it: it is
    the person as the host identified them, and the runtime's own audit entry for a
    decision also binds the authenticated caller.

    The runtime refuses an actor whose `id` or `name` is empty after trimming, or
    contains a control character or a line break, with 400 `INVALID_INPUT` and the
    detail `invalid-actor`. It sets no limit on their length beyond the deployment's
    request body limit.
    """

    id: str
    """The identifier the host knows the person by."""
    name: str
    """The person's name, and position where the host has it, as a marking writes it."""

class GuideDecisionResult(_WireModel):
    """The whole marking a decision led to."""

    rendered: str
    """The marking's own text, as `GuideCompiledResult.rendered` defines it."""
    assertions: List[AssertionReference]
    """The facts the marking states."""
    surfaces: List[RenderedSurface]
    """The marking's other surfaces that hold facts, as `GuideCompiledResult.surfaces`
    defines them.
    """
    basis: List[GuideBasis]
    """Each basis the marking rests on."""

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
    """JSON-pointer paths omitted by the selected profile."""
    counts: DocumentResponseCounts
    """Counts from the full result before projection."""

class RenderResponse(_WireModel):
    """Response body for Context rendering."""

    result: str
    """The rendered marking string."""
    assessment: Dict[str, Any]
    """What this render did to the state it was given: what was written, what was left out,
    what collapsed, what this format cannot write. Bound to this render, not to the
    format in the abstract.
    """

class ContextSchemeProcessResult(_WireModel):
    """Context envelope returned by scheme processing."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ProcessResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeValidateResult(_WireModel):
    """Context envelope returned by scheme validation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ValidateResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeExplainResult(_WireModel):
    """Context envelope returned by a scheme explanation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ExplanationTrace
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeSuggestResult(_WireModel):
    """Context envelope returned by scheme suggestions."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: SuggestResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeSuggestForCategoriesResult(_WireModel):
    """Context envelope returned by per-category scheme suggestions: the options keyed by
    category id, the same map a process call returns in `suggestionsFor`.
    """

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: Dict[str, SuggestResult]
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeAggregateResult(_WireModel):
    """Context envelope returned by scheme aggregation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: AggregateResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeScanResult(_WireModel):
    """Context envelope returned by scheme text scanning."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ScanResponseBody
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeRenderResult(_WireModel):
    """Context envelope returned by scheme rendering."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: RenderResponse
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeCoverageResult(_WireModel):
    """Context envelope returned by scheme coverage checks."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: CoverageReport
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeConceptDescriptionResult(_WireModel):
    """Context envelope returned by concept description."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: ConceptDescription
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeDiffResult(_WireModel):
    """Context envelope returned by scheme diff."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: DiffResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeNoticesResult(_WireModel):
    """Context envelope returned by scheme notice collection."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: List[Notice]
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextSchemeViewResult(_WireModel):
    """Context envelope returned by scheme structural view."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: StructuralView
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextGuideScanResult(_WireModel):
    """Context envelope returned by guide text scanning."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: List[GuideScanResult]
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextGuideEvaluationResult(_WireModel):
    """Context envelope returned by guide evaluation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: EvaluationResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextGuideViewResult(_WireModel):
    """Context envelope returned by guide structural view."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: StructuralView
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextAccessDecisionResult(_WireModel):
    """Context envelope returned by trusted-target access checks."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: AccessDecision
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextAccessRequirementsResult(_WireModel):
    """Context envelope returned by immutable-policy requirement description."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: AccessRequirementsDescription
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class CtxAccessRulesResponseBody(_WireModel):
    """Response body for GET /v1/ctx/{ctxId}/{version?}/access/rules: every rule in the
    context's access policy, with the policy's own marking.
    """

    marking: Optional[str] = None
    """The access policy document's own overall marking, exactly as its `access.marking`
    writes it. Display only: never interpreted. Omitted when the document declares none.
    """
    rules: List[AccessRuleDescription]
    """Descriptions for every rule in the access policy, in declared order."""

class _HealthResponse(_WireModel):
    """Response body for GET /v1/health"""

    status: Literal['ok']
    """Always `"ok"` while the server is running."""
    engine_version: str = Field(alias='engineVersion')
    """Engine package version exposed to clients."""
    engine_sha: str = Field(alias='engineSha')
    """Git commit SHA of the deployed build (from GIT_SHA env var, or empty string)."""
    git_tag: str = Field(alias='gitTag')
    """Git tag of the deployed build (from GIT_TAG env var, or empty string)."""
    openapi_version: str = Field(alias='openapiVersion')
    """OpenAPI spec version from info.version in openapi.yaml. SDKs compare this against
    their vendored spec.
    """
    abi_version: Literal['v1'] = Field(alias='abiVersion')
    """Version of the wire interface this server speaks, fixed at `v1`. A client can
    compare it against the version it was built for before making calls.
    """

class _CtxListResponseBody(_WireModel):
    """Response body for GET /v1/ctx: the context ids this caller may use."""

    contexts: List[str]
    """Context ids the caller may use, sorted alphabetically."""

class _CtxVersionsResponseBody(_WireModel):
    """Response body for GET /v1/ctx/{ctxId}: versions for a given context id."""

    id: str
    """Echoed context id."""
    versions: List[str]
    """Every installed version the caller may use, sorted highest-first."""

class ContextComponent(_WireModel):
    """Component reference echoed in a `CtxDescribeResponseBody`."""

    id: str
    """Component id from the context declaration."""
    version: str
    """Requested version literal (concrete semver or 'latest')."""
    resolved_version: str = Field(alias='resolvedVersion')
    """Concrete version after `latest` resolution."""
    layers: Optional[List[ContextComponent]] = None
    """Layers nested beneath this component, in composition order."""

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

class ContextDescription(_ContextDescriptionMixin):
    """Response body for GET /v1/ctx/{ctxId}/{version}: decomposed context."""

    id: str
    """Context id."""
    version: str
    """Concrete context version after `latest` resolution."""
    description: Optional[str] = None
    """Optional human-readable description copied from the declaration."""
    scheme: ContextComponent
    """The composed scheme (base of the layer stack)."""
    schemes: List[ContextSchemeDescriptor]
    """Every scheme this Context holds, primary first, each with the selector that
    addresses it.

    The scheme sub-resources under this Context take `?scheme={selector}`, and this is
    where the valid values come from. `scheme` above answers a different question: it
    names the component the Context resolved and the layers stacked on it, which is
    provenance rather than a selector.
    """
    guides: List[ContextComponent] = Field(default_factory=list)
    """Guide components in precedence order, or omitted when none."""
    access: Optional[ContextComponent] = None
    """Access policy component, or omitted when the context defines no access doc."""
    crosswalks: List[ContextComponent] = Field(default_factory=list)
    """Crosswalk components in declaration order, or omitted when the context declares
    none. A crosswalk the context follows at `latest` reports here the concrete version
    that answered. This is provenance; the source and target schemes and the reviewed
    mappings are on `crosswalk/describe`.
    """

class ContextCrosswalkTranslationResult(_WireModel):
    """Context envelope returned by a directional crosswalk translation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: Dict[str, Any]
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class CtxCrosswalkDescribeResponseBody(_WireModel):
    """Response body for GET /v1/ctx/{ctxId}/{version?}/crosswalk/describe: every crosswalk
    the context holds.

    A dedicated read rather than a member of the context description, because a
    crosswalk's reviewed mappings run to tens of kilobytes and every client reads the
    description when it connects, translating or not.
    """

    crosswalks: List[Dict[str, Any]]
    """Every crosswalk in the context, in declaration order."""

class ContextDocumentAuditResult(_WireModel):
    """Resolved Context envelope returned by document audit operations."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: DocumentAuditReport
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""

class ContextDocumentDecisionResult(_WireModel):
    """Resolved Context envelope returned by the document decision operation."""

    resolution: ContextResolution
    """Single resolved composition used throughout the operation."""
    result: DocumentDecisionResult
    """Typed operation result."""
    response_projection: Optional[DocumentResponseProjection] = Field(default=None, alias='responseProjection')
    """Projection metadata, present only for document operations."""


# Resolve postponed references after every generated declaration exists.
for _model_name in ['ArtifactReference', 'RuleReference', 'AssertionReference', 'AccessOperand', 'AccessComparisonResult', 'AccessRuleActivation', 'Assertion', 'ValidationError', 'EngineWarning', 'FixConceptReference', 'Fix', 'Change', 'ConceptColor', 'AggregateExplanation', 'ValidateResult', 'ProcessResult', 'TraceEntry', 'TraceRepair', 'TraceValidationIssue', 'TraceInference', 'ExplanationTrace', 'Suggestion', 'AggregateResult', 'DiffResult', 'ScanMatch', 'ScanLimits', 'UnreadMark', 'ScanResponseBody', 'AccessRuleResult', 'AccessDecision', 'GuideRule', 'GuideScanSpan', 'GuideScanResult', 'GuideBreakdownEntry', 'EvaluationResult', 'CoverageReport', 'ConceptDescription', 'Notice', 'SuggestResult', 'AccessRuleDescription', 'AccessRequirementsDescription', 'ConceptView', 'StructuralViewCategory', 'StructuralView', 'MarkingValidation', 'DocumentWholeSurface', 'AuditWhole', 'UnmarkedSpan', 'AuditPart', 'Term', 'ReferenceSurfaceLabel', 'MarkingColorRule', 'SchemeSummary', 'CategoryView', 'FormatView', 'LabelPresetView', 'SchemeScope', 'DocumentAuditReport', 'ContextResolution', 'AssessmentLimitation', 'ContentEvidenceSpan', 'GuideSummary', 'DocumentPassage', 'GuideNomination', 'GuideFindingDetermination', 'ManualGuideSelectionInput', 'ManualGuideSelection', 'GuideDeterminationInput', 'GuideRuleSelection', 'GuideFactReference', 'AssertionSupport', 'GuideBasis', 'RenderedSurface', 'GuideComputedRule', 'GuideCompiledDetail', 'GuideCompiledResult', 'GuideUnitEvaluation', 'GuideContentEvaluation', 'GuideScopeCoverage', 'DocumentGuideAssessment', 'GuideActor', 'GuideDecisionResult', 'GuideDecisionRecord', 'DocumentDecisionResult', 'DocumentResponseCounts', 'DocumentResponseProjection', 'RenderResponse', 'ContextSchemeProcessResult', 'ContextSchemeValidateResult', 'ContextSchemeExplainResult', 'ContextSchemeSuggestResult', 'ContextSchemeSuggestForCategoriesResult', 'ContextSchemeAggregateResult', 'ContextSchemeScanResult', 'ContextSchemeRenderResult', 'ContextSchemeCoverageResult', 'ContextSchemeConceptDescriptionResult', 'ContextSchemeDiffResult', 'ContextSchemeNoticesResult', 'ContextSchemeViewResult', 'ContextGuideScanResult', 'ContextGuideEvaluationResult', 'ContextGuideViewResult', 'ContextAccessDecisionResult', 'ContextAccessRequirementsResult', 'CtxAccessRulesResponseBody', '_HealthResponse', '_CtxListResponseBody', '_CtxVersionsResponseBody', 'ContextComponent', 'ContextSchemeDescriptor', 'ContextDescription', 'ContextCrosswalkTranslationResult', 'CtxCrosswalkDescribeResponseBody', 'ContextDocumentAuditResult', 'ContextDocumentDecisionResult']:
    globals()[_model_name].model_rebuild()
del _model_name


# The contract's required members, for from_dict to check before a model
# validates a response. Generated from components.schemas; see
# _model_helpers._check_wire_shape for how a shape is read.
_WIRE_SHAPES: Dict[str, Any] = {'AccessComparisonResult': {'r': [('left', False),
                                  ('operator', False),
                                  ('right', False),
                                  ('matched', False)],
                            'p': {'left': 'AccessOperand', 'right': 'AccessOperand'}},
 'AccessDecision': {'r': [('granted', False), ('rules', False), ('warnings', False)],
                    'p': {'rules': {'i': 'AccessRuleResult'},
                          'warnings': {'i': 'Warning'}}},
 'AccessOperand': {'r': [('source', False)],
                   'p': {'assertions': {'i': 'AssertionReference'}}},
 'AccessRequirementsDescription': {'r': [('assertions', False),
                                         ('assertionDisplays', False),
                                         ('access', False),
                                         ('scheme', False),
                                         ('appliedRules', False),
                                         ('rules', False),
                                         ('combinedRequirementText', False),
                                         ('combinedAttributesNeeded', False)],
                                   'p': {'assertions': {'i': 'Assertion'},
                                         'access': 'ArtifactReference',
                                         'scheme': 'ArtifactReference',
                                         'appliedRules': {'i': 'RuleReference'},
                                         'rules': {'i': 'AccessRuleDescription'}}},
 'AccessRuleActivation': {'r': [('matched', False),
                                ('assertions', False),
                                ('contextPaths', False)],
                          'p': {'assertions': {'i': 'AssertionReference'}}},
 'AccessRuleDescription': {'r': [('rule', False),
                                 ('access', False),
                                 ('scheme', False),
                                 ('name', False),
                                 ('requirementText', False),
                                 ('attributesNeeded', False),
                                 ('dependsOn', False),
                                 ('overrides', False)],
                           'p': {'rule': 'RuleReference',
                                 'access': 'ArtifactReference',
                                 'scheme': 'ArtifactReference',
                                 'dependsOn': {'i': 'RuleReference'},
                                 'overrides': {'i': 'RuleReference'}}},
 'AccessRuleResult': {'r': [('ruleIndex', False),
                            ('name', False),
                            ('granted', False),
                            ('skipped', False),
                            ('activation', False),
                            ('comparisons', False),
                            ('rule', False)],
                      'p': {'activation': 'AccessRuleActivation',
                            'comparisons': {'i': 'AccessComparisonResult'},
                            'rule': 'RuleReference',
                            'modernizedFrom': {'i': 'ConceptModernization'}}},
 'AggregateExplanation': {'r': [('operation', False),
                                ('category', False),
                                ('reason', False)]},
 'AggregateResult': {'r': [('assertions', False),
                           ('rendered', False),
                           ('valid', False),
                           ('errors', False),
                           ('warnings', False),
                           ('appliedFixes', False),
                           ('proposedFixes', False),
                           ('notices', False)],
                     'p': {'explanations': {'i': 'AggregateExplanation'},
                           'assertions': {'i': 'Assertion'},
                           'displayColor': 'ConceptColor',
                           'errors': {'i': 'ValidationError'},
                           'warnings': {'i': 'Warning'},
                           'appliedFixes': {'i': 'Change'},
                           'proposedFixes': {'i': 'Fix'},
                           'notices': {'i': 'Notice'}}},
 'ArtifactReference': {'r': [('kind', False), ('id', False), ('version', False)]},
 'Assertion': {'r': [('categoryId', False),
                     ('conceptId', False),
                     ('confidence', False),
                     ('source', False)]},
 'AssertionRef': {'r': [('conceptId', False), ('categoryId', False)]},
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
 'CategoryView': {'r': [('id', False), ('label', False), ('rollup', False)],
                  'p': {'defaultConcept': 'ConditionalDefaultConcept'}},
 'Change': {'r': [('ruleId', False), ('action', False), ('message', False)],
            'p': {'add': {'i': 'FixConceptReference'},
                  'remove': {'i': 'FixConceptReference'}}},
 'CharacterWindow': {'r': [('chars', False)]},
 'CheckCoverageResult': {'r': [('covered', False),
                               ('missing', False),
                               ('missingLabels', False),
                               ('excess', False),
                               ('excessLabels', False),
                               ('rendered', False)],
                         'p': {'explanations': {'i': 'AggregateExplanation'},
                               'missing': {'i': 'Assertion'},
                               'excess': {'i': 'Assertion'},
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
 'ConceptRef': {'r': [('id', False)]},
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
 'ConditionalDefaultConcept': {'r': [('concept', False), ('when', False)],
                               'p': {'when': 'RuleWhen'}},
 'ContentEvidenceSpan': {'r': [('start', False),
                               ('end', False),
                               ('offsetEncoding', False),
                               ('rule', False)],
                         'p': {'rule': 'RuleReference'}},
 'ContextAccessDecisionResult': {'r': [('resolution', False), ('result', False)],
                                 'p': {'resolution': 'ContextResolution',
                                       'result': 'AccessDecision',
                                       'responseProjection': 'DocumentResponseProjection'}},
 'ContextAccessRequirementsResult': {'r': [('resolution', False), ('result', False)],
                                     'p': {'resolution': 'ContextResolution',
                                           'result': 'AccessRequirementsDescription',
                                           'responseProjection': 'DocumentResponseProjection'}},
 'ContextCrosswalkCandidate': {'r': [('disposition', False),
                                     ('id', False),
                                     ('reason', False)],
                               'p': {'when': 'CrosswalkSelectionCondition',
                                     'score': {'i': 'AssertionReference'},
                                     'sources': {'i': 'AssertionReference'},
                                     'mappings': {'i': 'CrosswalkMapping'},
                                     'targets': {'i': 'CrosswalkTarget'}}},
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
 'ContextCrosswalkTranslationResult': {'r': [('resolution', False), ('result', False)],
                                       'p': {'resolution': 'ContextResolution',
                                             'result': 'CrosswalkTranslationResult',
                                             'responseProjection': 'DocumentResponseProjection'}},
 'ContextDocumentAuditResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'DocumentAuditReport',
                                      'responseProjection': 'DocumentResponseProjection'}},
 'ContextDocumentDecisionResult': {'r': [('resolution', False), ('result', False)],
                                   'p': {'resolution': 'ContextResolution',
                                         'result': 'DocumentDecisionResult',
                                         'responseProjection': 'DocumentResponseProjection'}},
 'ContextGuideEvaluationResult': {'r': [('resolution', False), ('result', False)],
                                  'p': {'resolution': 'ContextResolution',
                                        'result': 'EvaluationResult',
                                        'responseProjection': 'DocumentResponseProjection'}},
 'ContextGuideScanResult': {'r': [('resolution', False), ('result', False)],
                            'p': {'resolution': 'ContextResolution',
                                  'result': {'i': 'GuideScanResult'},
                                  'responseProjection': 'DocumentResponseProjection'}},
 'ContextGuideViewResult': {'r': [('resolution', False), ('result', False)],
                            'p': {'resolution': 'ContextResolution',
                                  'result': 'GuideViewResponse',
                                  'responseProjection': 'DocumentResponseProjection'}},
 'ContextResolution': {'r': [('contextId', False),
                             ('resolvedVersion', False),
                             ('artifacts', False)],
                       'p': {'artifacts': {'i': 'ArtifactReference'}}},
 'ContextSchemeAggregateResult': {'r': [('resolution', False), ('result', False)],
                                  'p': {'resolution': 'ContextResolution',
                                        'result': 'AggregateResult',
                                        'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeConceptDescriptionResult': {'r': [('resolution', False),
                                                 ('result', False)],
                                           'p': {'resolution': 'ContextResolution',
                                                 'result': 'ConceptDescription',
                                                 'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeCoverageResult': {'r': [('resolution', False), ('result', False)],
                                 'p': {'resolution': 'ContextResolution',
                                       'result': 'CheckCoverageResult',
                                       'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeDescriptor': {'r': [('selector', False),
                                   ('id', False),
                                   ('version', False),
                                   ('roles', False)]},
 'ContextSchemeDiffResult': {'r': [('resolution', False), ('result', False)],
                             'p': {'resolution': 'ContextResolution',
                                   'result': 'DiffResult',
                                   'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeExplainResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'ExplanationTrace',
                                      'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeNoticesResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': {'i': 'Notice'},
                                      'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeProcessResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'ProcessResult',
                                      'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeRenderResult': {'r': [('resolution', False), ('result', False)],
                               'p': {'resolution': 'ContextResolution',
                                     'result': 'RenderResponse',
                                     'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeScanResult': {'r': [('resolution', False), ('result', False)],
                             'p': {'resolution': 'ContextResolution',
                                   'result': 'ScanResponseBody',
                                   'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeSuggestForCategoriesResult': {'r': [('resolution', False),
                                                   ('result', False)],
                                             'p': {'resolution': 'ContextResolution',
                                                   'result': 'SuggestResultsByCategory',
                                                   'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeSuggestResult': {'r': [('resolution', False), ('result', False)],
                                'p': {'resolution': 'ContextResolution',
                                      'result': 'SuggestResult',
                                      'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeValidateResult': {'r': [('resolution', False), ('result', False)],
                                 'p': {'resolution': 'ContextResolution',
                                       'result': 'ValidateResult',
                                       'responseProjection': 'DocumentResponseProjection'}},
 'ContextSchemeViewResult': {'r': [('resolution', False), ('result', False)],
                             'p': {'resolution': 'ContextResolution',
                                   'result': 'SchemeViewResponse',
                                   'responseProjection': 'DocumentResponseProjection'}},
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
                            ('reason', False)],
                      'p': {'source': 'AssertionReference',
                            'targets': {'i': 'CrosswalkTarget'}}},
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
                            'targets': {'i': 'CrosswalkTarget'}}},
 'CrosswalkSelectionCondition': {'p': {'any': {'i': 'AssertionReference'},
                                       'all': {'i': 'AssertionReference'},
                                       'none': {'i': 'AssertionReference'}}},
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
                               'p': {'targets': {'i': 'CrosswalkTarget'}}},
 'CrosswalkTarget': {'r': [('categoryId', False), ('conceptId', False)]},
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
 'CtxAccessRulesResponseBody': {'r': [('rules', False)],
                                'p': {'rules': {'i': 'AccessRuleDescription'}}},
 'CtxComponentDescriptor': {'r': [('id', False),
                                  ('version', False),
                                  ('resolvedVersion', False)],
                            'p': {'layers': {'i': 'CtxComponentDescriptor'}}},
 'CtxCrosswalkDescribeResponseBody': {'r': [('crosswalks', False)],
                                      'p': {'crosswalks': {'i': 'ContextCrosswalkDescriptor'}}},
 'CtxDescribeResponseBody': {'r': [('id', False),
                                   ('version', False),
                                   ('scheme', False),
                                   ('schemes', False)],
                             'p': {'scheme': 'CtxComponentDescriptor',
                                   'schemes': {'i': 'ContextSchemeDescriptor'},
                                   'guides': {'i': 'CtxComponentDescriptor'},
                                   'access': 'CtxComponentDescriptor',
                                   'crosswalks': {'i': 'CtxComponentDescriptor'}}},
 'CtxListResponseBody': {'r': [('contexts', False)]},
 'CtxVersionsResponseBody': {'r': [('id', False), ('versions', False)]},
 'DiffResult': {'r': [('added', False), ('removed', False), ('common', False)],
                'p': {'added': {'i': 'Assertion'},
                      'removed': {'i': 'Assertion'},
                      'common': {'i': 'Assertion'}}},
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
                                   'unitCoverage': {'i': 'GuideScopeCoverage'},
                                   'determinedRequiredWhole': 'GuideCompiledResult',
                                   'projectedRequiredWhole': 'GuideCompiledResult',
                                   'determinedWholeCoverage': 'CheckCoverageResult',
                                   'projectedWholeCoverage': 'CheckCoverageResult'}},
 'DocumentMarkingRequirements': {'r': [('whole', False), ('part', False)]},
 'DocumentPartAssessment': {'r': [('marking', False),
                                  ('start', False),
                                  ('end', False),
                                  ('offsetEncoding', False),
                                  ('scopeId', False),
                                  ('validation', False)],
                            'p': {'validation': 'MarkingValidation'}},
 'DocumentPassage': {'r': [('start', False),
                           ('end', False),
                           ('offsetEncoding', False)]},
 'DocumentResponseCounts': {'r': [('nominations', False),
                                  ('evidenceSpans', False),
                                  ('guideUnits', False)]},
 'DocumentResponseProjection': {'r': [('profile', False),
                                      ('detailsComplete', False),
                                      ('omittedFields', False),
                                      ('counts', False)],
                                'p': {'counts': 'DocumentResponseCounts'}},
 'DocumentUnmarkedSpan': {'r': [('scopeId', False),
                                ('start', False),
                                ('end', False),
                                ('offsetEncoding', False)]},
 'DocumentWholeOccurrence': {'r': [('marking', False),
                                   ('start', False),
                                   ('end', False),
                                   ('offsetEncoding', False)],
                             'p': {'surfaces': {'i': 'DocumentWholeSurface'}}},
 'DocumentWholeSurface': {'r': [('surface', False),
                                ('marking', False),
                                ('start', False),
                                ('end', False),
                                ('offsetEncoding', False)]},
 'EmbeddedMarkingStyle': {'r': [('pattern', False), ('template', False)]},
 'EvaluationResult': {'r': [('selectedRules', False),
                            ('activeComputedRules', False),
                            ('effectiveMarkings', False),
                            ('aggregatedMarking', False),
                            ('breakdown', False),
                            ('contributingBreakdown', False)],
                      'p': {'explanations': {'i': 'AggregateExplanation'},
                            'selectedRules': {'i': 'GuideRule'},
                            'activeComputedRules': {'i': 'GuideRule'},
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
                            'finalAssertions': {'i': 'Assertion'}}},
 'Fix': {'r': [('message', False),
               ('rendered', False),
               ('keeps', False),
               ('adds', False),
               ('removes', False)],
         'p': {'keeps': {'i': 'FixConceptReference'},
               'adds': {'i': 'FixConceptReference'},
               'removes': {'i': 'FixConceptReference'}}},
 'FixConceptReference': {'r': [('conceptId', False), ('categoryId', False)]},
 'FormatHeaderAssociation': {'r': [('concept', False),
                                   ('headerCategory', False),
                                   ('category', False),
                                   ('position', False)]},
 'FormatSyntax': {'r': [('type', False)]},
 'FormatView': {'r': [('categoryOrder', False),
                      ('id', False),
                      ('mode', False),
                      ('surface', False)],
                'p': {'categoryTiers': 'CategoryTierMap',
                      'headers': {'i': 'FormatHeaderAssociation'},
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
                         'p': {'assertions': {'i': 'AssertionReference'},
                               'surfaces': {'i': 'RenderedSurface'},
                               'basis': {'i': 'GuideBasis'}}},
 'GuideDeterminationInput': {'r': [('findings', False), ('manualSelections', False)],
                             'p': {'findings': {'i': 'GuideFindingDetermination'},
                                   'manualSelections': {'i': 'ManualGuideSelectionInput'}}},
 'GuideFactReference': {'r': [('kind', False), ('factId', False)]},
 'GuideFindingDetermination': {'r': [('findingId', False), ('decision', False)]},
 'GuideMatchSpec': {'r': [('type', False)]},
 'GuideNomination': {'r': [('findingId', False),
                           ('origin', False),
                           ('rule', False),
                           ('ruleName', False),
                           ('passage', False),
                           ('evidence', False),
                           ('proposedAssertions', False),
                           ('proposedRendered', False),
                           ('scopeId', False),
                           ('covered', False)],
                     'p': {'rule': 'RuleReference',
                           'passage': 'DocumentPassage',
                           'evidence': {'i': 'ContentEvidenceSpan'},
                           'proposedAssertions': {'i': 'AssertionReference'}}},
 'GuideRule': {'r': [('id', False), ('name', False), ('outcome', False)],
               'p': {'match': {'i': 'MatchNode'},
                     'outcome': 'GuideRuleOutcome',
                     'when': 'GuideWhen'}},
 'GuideRuleOutcome': {'p': {'concepts': {'i': 'ConceptRef'}}},
 'GuideRuleSelection': {'r': [('guideId', False), ('ruleId', False)]},
 'GuideRuleView': {'r': [('id', False),
                         ('name', False),
                         ('outcomeText', False),
                         ('isComputed', False),
                         ('keywords', False),
                         ('matcherLabels', False),
                         ('dependsOn', False),
                         ('dependsOnNames', False),
                         ('overrides', False),
                         ('overrideNames', False)]},
 'GuideScanResult': {'r': [('rule', False),
                           ('guideId', False),
                           ('matchedKeywords', False),
                           ('spans', False)],
                     'p': {'rule': 'GuideRule', 'spans': {'i': 'GuideScanSpan'}}},
 'GuideScanSpan': {'r': [('keyword', False), ('start', False), ('end', False)]},
 'GuideScopeCoverage': {'r': [('scopeId', False),
                              ('determinedCoverage', True),
                              ('projectedCoverage', True)],
                        'p': {'determinedCoverage': 'CheckCoverageResult',
                              'projectedCoverage': 'CheckCoverageResult'}},
 'GuideSummary': {'r': [('id', False),
                        ('kind', False),
                        ('name', False),
                        ('version', False)]},
 'GuideUnitEvaluation': {'r': [('determined', True),
                               ('end', False),
                               ('offsetEncoding', False),
                               ('projected', True),
                               ('scopeId', False),
                               ('start', False)],
                         'p': {'determined': 'GuideCompiledResult',
                               'projected': 'GuideCompiledResult'}},
 'GuideViewResponse': {'r': [('id', False),
                             ('name', False),
                             ('description', False),
                             ('categories', False),
                             ('uncategorized', False)],
                       'p': {'categories': {'i': {'r': [('id', False),
                                                        ('label', False),
                                                        ('items', False)],
                                                  'p': {'items': {'i': 'GuideRuleView'}}}},
                             'uncategorized': {'i': 'GuideRuleView'}}},
 'GuideWhen': {'p': {'any': {'i': 'GuideWhenNode'},
                     'all': {'i': 'GuideWhenNode'},
                     'none': {'i': 'GuideWhenNode'}}},
 'GuideWhenHas': {'r': [('has', False)]},
 'GuideWhenNode': {'u': [{'k': 'object', 's': 'GuideWhenHas', 'r': [('has', False)]},
                         {'k': 'object',
                          's': 'GuideWhenTest',
                          'c': {'operator': ['has_concept',
                                             'not_has_concept',
                                             'has_content',
                                             'count_gt',
                                             'count_gte',
                                             'count_eq',
                                             'count_lt',
                                             'count_lte']},
                          'r': [('operator', False)]},
                         {'k': 'object', 's': 'GuideWhen'}]},
 'GuideWhenTest': {'r': [('operator', False)]},
 'HealthResponse': {'r': [('status', False),
                          ('engineVersion', False),
                          ('engineSha', False),
                          ('gitTag', False),
                          ('openapiVersion', False),
                          ('abiVersion', False)]},
 'InputSpan': {'r': [('start', False), ('end', False), ('text', False)]},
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
 'MarkingColorRule': {'r': [('color', False)],
                      'p': {'when': 'RuleWhen', 'color': 'ConceptColor'}},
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
                             'appliedFixes': {'i': 'Change'}}},
 'MatchAllNode': {'r': [('all', False), ('within', False)],
                  'p': {'all': {'i': 'MatchNode'}, 'within': 'Win'}},
 'MatchAnyNode': {'r': [('any', False)], 'p': {'any': {'i': 'MatchNode'}}},
 'MatchContextExpression': {'r': [('candidate', False),
                                  ('cue', False),
                                  ('within', False)],
                            'p': {'candidate': 'MatchNode',
                                  'cue': 'MatchNode',
                                  'within': 'Win'}},
 'MatchContextNode': {'r': [('context', False)],
                      'p': {'context': 'MatchContextExpression'}},
 'MatchNearExpression': {'r': [('a', False), ('b', False), ('within', False)],
                         'p': {'a': 'MatchNode', 'b': 'MatchNode', 'within': 'Win'}},
 'MatchNearNode': {'r': [('near', False)], 'p': {'near': 'MatchNearExpression'}},
 'MatchNode': {'u': [{'k': 'object', 's': 'GuideMatchSpec', 'r': [('type', False)]},
                     {'k': 'object', 's': 'MatchAnyNode', 'r': [('any', False)]},
                     {'k': 'object',
                      's': 'MatchAllNode',
                      'r': [('all', False), ('within', False)]},
                     {'k': 'object',
                      's': 'MatchNotNode',
                      'r': [('not', False), ('of', False), ('within', False)]},
                     {'k': 'object', 's': 'MatchNearNode', 'r': [('near', False)]},
                     {'k': 'object',
                      's': 'MatchContextNode',
                      'r': [('context', False)]},
                     {'k': 'object',
                      's': 'MatchValidateNode',
                      'r': [('validate', False)]}]},
 'MatchNotNode': {'r': [('not', False), ('of', False), ('within', False)],
                  'p': {'not': 'MatchNode', 'of': 'MatchNode', 'within': 'Win'}},
 'MatchValidateNode': {'r': [('validate', False)],
                       'p': {'validate': 'MatchValidationExpression'}},
 'MatchValidationExpression': {'r': [('candidate', False), ('with', False)],
                               'p': {'candidate': 'MatchNode'}},
 'Notice': {'r': [('conceptId', False),
                  ('conceptName', False),
                  ('type', False),
                  ('text', False),
                  ('required', False)]},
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
                         'proposedFixes': {'i': 'Fix'},
                         'renders': 'RenderResultsByFormat',
                         'suggestionsFor': 'SuggestResultsByCategory'}},
 'RecognitionCorrection': {'r': [('start', False),
                                 ('end', False),
                                 ('original', False),
                                 ('replacement', False),
                                 ('reason', False)]},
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
                      'p': {'emitted': {'i': 'AssertionRef'},
                            'omitted': {'i': 'AssertionRef'},
                            'collapsed': {'i': {'i': 'AssertionRef'}},
                            'conflicts': {'i': 'RenderFieldConflict'},
                            'unrepresentable': {'i': 'UnrepresentableValue'}}},
 'RenderFieldConflict': {'r': [('field', False), ('assertions', False)],
                         'p': {'assertions': {'i': 'AssertionRef'}}},
 'RenderResponse': {'r': [('result', False), ('assessment', False)],
                    'p': {'assessment': 'RenderAssessment'}},
 'RenderResult': {'r': [('rendered', False), ('assessment', False)],
                  'p': {'assessment': 'RenderAssessment'}},
 'RenderResultsByFormat': {'v': 'RenderResult', 'd': []},
 'RenderedSurface': {'r': [('scopeId', False),
                           ('label', False),
                           ('rendered', False),
                           ('valid', False),
                           ('errors', False)],
                     'p': {'errors': {'i': 'ValidationError'}}},
 'RuleReference': {'r': [('artifact', False), ('ruleId', False), ('ruleDigest', False)],
                   'p': {'artifact': 'ArtifactReference'}},
 'RuleWhen': {'u': [{'k': 'array'},
                    {'k': 'object',
                     's': 'RuleWhenQuantifier',
                     'c': {'target': ['contributors'],
                           'quantifier': ['any', 'all', 'none']}}]},
 'RuleWhenNode': {'u': [{'k': 'object',
                         'c': {'operator': ['has_content',
                                            'has_concept',
                                            'not_has_concept',
                                            'count_gt',
                                            'count_gte',
                                            'count_eq',
                                            'count_lt',
                                            'count_lte',
                                            'min_rank',
                                            'subset_of',
                                            'shares_concept_with',
                                            'every_has_concept',
                                            'any_lacks_concept'],
                               'role': ['whole', 'part'],
                               'target': ['self', 'context', 'contributors']}},
                        {'k': 'object',
                         's': 'RuleWhenQuantifier',
                         'c': {'target': ['contributors'],
                               'quantifier': ['any', 'all', 'none']}}]},
 'RuleWhenQuantifier': {'p': {'any': {'i': 'RuleWhenNode'},
                              'all': {'i': 'RuleWhenNode'},
                              'none': {'i': 'RuleWhenNode'}}},
 'ScanLimits': {'r': [('status', False), ('regionsFound', False)]},
 'ScanResponseBody': {'r': [('results', False), ('unread', False), ('limits', False)],
                      'p': {'results': {'i': 'ScanResult'},
                            'unread': {'i': 'UnreadMark'},
                            'limits': 'ScanLimits'}},
 'ScanResult': {'r': [('marking', False),
                      ('start', False),
                      ('end', False),
                      ('result', False),
                      ('type', False),
                      ('wrapped', False),
                      ('role', False)],
                'p': {'result': 'ValidateResult', 'proposedFixes': {'i': 'Fix'}}},
 'SchemeScope': {'r': [('id', False), ('label', False)]},
 'SchemeSummary': {'r': [('id', False),
                         ('version', False),
                         ('name', False),
                         ('hasParts', False),
                         ('referenceSurfaceLabel', False)],
                   'p': {'colorRules': {'i': 'MarkingColorRule'},
                         'referenceSurfaceLabel': 'ReferenceSurfaceLabel',
                         'contextFormats': {'r': [('whole', False), ('part', False)]},
                         'embeddedMarking': {'i': 'EmbeddedMarkingStyle'}}},
 'SchemeViewResponse': {'r': [('id', False),
                              ('name', False),
                              ('description', False),
                              ('categories', False),
                              ('uncategorized', False)],
                        'p': {'categories': {'i': {'r': [('id', False),
                                                         ('label', False),
                                                         ('items', False)],
                                                   'p': {'items': {'i': 'ConceptView'}}}},
                              'uncategorized': {'i': 'ConceptView'}}},
 'SuggestResult': {'r': [('suggestions', False), ('warnings', False)],
                   'p': {'suggestions': {'i': 'Suggestion'},
                         'warnings': {'i': 'Warning'}}},
 'SuggestResultsByCategory': {'v': 'SuggestResult', 'd': []},
 'Suggestion': {'r': [('conceptId', False),
                      ('categoryId', False),
                      ('label', False),
                      ('description', False),
                      ('name', False),
                      ('views', False),
                      ('group', False),
                      ('selected', False),
                      ('order', False)]},
 'TextValueEncoding': {'r': [('type', False)]},
 'TierComposition': {'r': [('tier', False), ('attachedBy', False)]},
 'TokenWindow': {'r': [('tokens', False)]},
 'TraceEntry': {'r': [('stage', False), ('action', False), ('detail', False)]},
 'TraceInference': {'r': [('ruleId', False),
                          ('conceptId', False),
                          ('explanation', False)]},
 'TraceRepair': {'r': [('ruleId', False),
                       ('description', False),
                       ('before', False),
                       ('after', False)]},
 'TraceValidationIssue': {'r': [('constraintId', False), ('message', False)]},
 'UnreadMark': {'r': [('text', False),
                      ('start', False),
                      ('end', False),
                      ('inner', False),
                      ('leading', False)],
                'p': {'proposedFixes': {'i': 'Fix'}}},
 'UnrepresentableFact': {'r': [('conceptId', False), ('reason', False)]},
 'UnrepresentableOutput': {'r': [('output', False), ('reason', False)]},
 'UnrepresentableValue': {'u': [{'k': 'object',
                                 's': 'UnrepresentableFact',
                                 'c': {'reason': ['unframable',
                                                  'reserved-literal',
                                                  'ambiguous-identity',
                                                  'no-field',
                                                  'no-view',
                                                  'value-lossy']},
                                 'r': [('conceptId', False), ('reason', False)]},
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
 'ValidationError': {'r': [('constraintId', False), ('message', False)]},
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
 'Warning': {'r': [('kind', False), ('message', False)]},
 'Win': {'u': [{'k': 'object', 's': 'TokenWindow', 'r': [('tokens', False)]},
               {'k': 'object', 's': 'CharacterWindow', 'r': [('chars', False)]}]}}

# The OpenAPI component each public model is generated from, where
# it has one. A component that requires nothing has no table entry.
_MODEL_SHAPES: Dict[str, str] = {
    'ArtifactReference': 'ArtifactReference',
    'RuleReference': 'RuleReference',
    'AssertionReference': 'AssertionReference',
    'AccessOperand': 'AccessOperand',
    'AccessComparisonResult': 'AccessComparisonResult',
    'AccessRuleActivation': 'AccessRuleActivation',
    'Assertion': 'Assertion',
    'ValidationError': 'ValidationError',
    'EngineWarning': 'Warning',
    'FixConceptReference': 'FixConceptReference',
    'Fix': 'Fix',
    'Change': 'Change',
    'ConceptColor': 'ConceptColor',
    'AggregateExplanation': 'AggregateExplanation',
    'ValidateResult': 'ValidateResult',
    'ProcessResult': 'ProcessResult',
    'TraceEntry': 'TraceEntry',
    'TraceRepair': 'TraceRepair',
    'TraceValidationIssue': 'TraceValidationIssue',
    'TraceInference': 'TraceInference',
    'ExplanationTrace': 'ExplanationTrace',
    'Suggestion': 'Suggestion',
    'AggregateResult': 'AggregateResult',
    'DiffResult': 'DiffResult',
    'ScanMatch': 'ScanResult',
    'ScanLimits': 'ScanLimits',
    'UnreadMark': 'UnreadMark',
    'ScanResponseBody': 'ScanResponseBody',
    'AccessRuleResult': 'AccessRuleResult',
    'AccessDecision': 'AccessDecision',
    'GuideRule': 'GuideRule',
    'GuideScanSpan': 'GuideScanSpan',
    'GuideScanResult': 'GuideScanResult',
    'GuideBreakdownEntry': 'GuideBreakdownEntry',
    'EvaluationResult': 'EvaluationResult',
    'CoverageReport': 'CheckCoverageResult',
    'ConceptDescription': 'ConceptDescription',
    'Notice': 'Notice',
    'SuggestResult': 'SuggestResult',
    'AccessRuleDescription': 'AccessRuleDescription',
    'AccessRequirementsDescription': 'AccessRequirementsDescription',
    'ConceptView': 'ConceptView',
    'StructuralView': 'SchemeViewResponse',
    'MarkingValidation': 'MarkingValidation',
    'DocumentWholeSurface': 'DocumentWholeSurface',
    'UnmarkedSpan': 'DocumentUnmarkedSpan',
    'Term': 'Term',
    'ReferenceSurfaceLabel': 'ReferenceSurfaceLabel',
    'MarkingColorRule': 'MarkingColorRule',
    'SchemeSummary': 'SchemeSummary',
    'CategoryView': 'CategoryView',
    'FormatView': 'FormatView',
    'LabelPresetView': 'LabelPresetView',
    'SchemeScope': 'SchemeScope',
    'DocumentAuditReport': 'DocumentAuditReport',
    'ContextResolution': 'ContextResolution',
    'AssessmentLimitation': 'AssessmentLimitation',
    'ContentEvidenceSpan': 'ContentEvidenceSpan',
    'GuideSummary': 'GuideSummary',
    'DocumentPassage': 'DocumentPassage',
    'GuideNomination': 'GuideNomination',
    'GuideFindingDetermination': 'GuideFindingDetermination',
    'ManualGuideSelectionInput': 'ManualGuideSelectionInput',
    'ManualGuideSelection': 'ManualGuideSelection',
    'GuideDeterminationInput': 'GuideDeterminationInput',
    'GuideRuleSelection': 'GuideRuleSelection',
    'GuideFactReference': 'GuideFactReference',
    'AssertionSupport': 'AssertionSupport',
    'GuideBasis': 'GuideBasis',
    'RenderedSurface': 'RenderedSurface',
    'GuideComputedRule': 'GuideComputedRule',
    'GuideCompiledDetail': 'GuideCompiledDetail',
    'GuideCompiledResult': 'GuideCompiledResult',
    'GuideUnitEvaluation': 'GuideUnitEvaluation',
    'GuideContentEvaluation': 'GuideContentEvaluation',
    'GuideScopeCoverage': 'GuideScopeCoverage',
    'DocumentGuideAssessment': 'DocumentGuideAssessment',
    'GuideActor': 'GuideActor',
    'GuideDecisionResult': 'GuideDecisionResult',
    'GuideDecisionRecord': 'GuideDecisionRecord',
    'DocumentDecisionResult': 'DocumentDecisionResult',
    'DocumentResponseCounts': 'DocumentResponseCounts',
    'DocumentResponseProjection': 'DocumentResponseProjection',
    'RenderResponse': 'RenderResponse',
    'ContextSchemeProcessResult': 'ContextSchemeProcessResult',
    'ContextSchemeValidateResult': 'ContextSchemeValidateResult',
    'ContextSchemeExplainResult': 'ContextSchemeExplainResult',
    'ContextSchemeSuggestResult': 'ContextSchemeSuggestResult',
    'ContextSchemeSuggestForCategoriesResult': 'ContextSchemeSuggestForCategoriesResult',
    'ContextSchemeAggregateResult': 'ContextSchemeAggregateResult',
    'ContextSchemeScanResult': 'ContextSchemeScanResult',
    'ContextSchemeRenderResult': 'ContextSchemeRenderResult',
    'ContextSchemeCoverageResult': 'ContextSchemeCoverageResult',
    'ContextSchemeConceptDescriptionResult': 'ContextSchemeConceptDescriptionResult',
    'ContextSchemeDiffResult': 'ContextSchemeDiffResult',
    'ContextSchemeNoticesResult': 'ContextSchemeNoticesResult',
    'ContextSchemeViewResult': 'ContextSchemeViewResult',
    'ContextGuideScanResult': 'ContextGuideScanResult',
    'ContextGuideEvaluationResult': 'ContextGuideEvaluationResult',
    'ContextGuideViewResult': 'ContextGuideViewResult',
    'ContextAccessDecisionResult': 'ContextAccessDecisionResult',
    'ContextAccessRequirementsResult': 'ContextAccessRequirementsResult',
    'CtxAccessRulesResponseBody': 'CtxAccessRulesResponseBody',
    '_HealthResponse': 'HealthResponse',
    '_CtxListResponseBody': 'CtxListResponseBody',
    '_CtxVersionsResponseBody': 'CtxVersionsResponseBody',
    'ContextComponent': 'CtxComponentDescriptor',
    'ContextSchemeDescriptor': 'ContextSchemeDescriptor',
    'ContextDescription': 'CtxDescribeResponseBody',
    'ContextCrosswalkTranslationResult': 'ContextCrosswalkTranslationResult',
    'CtxCrosswalkDescribeResponseBody': 'CtxCrosswalkDescribeResponseBody',
    'ContextDocumentAuditResult': 'ContextDocumentAuditResult',
    'ContextDocumentDecisionResult': 'ContextDocumentDecisionResult',
}
