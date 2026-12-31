# <img src="assets/icon.svg" alt="" width="32"> EzClassify Python SDK

[![CI](https://github.com/ezclassify/sdk-python/actions/workflows/ci.yml/badge.svg)](https://github.com/ezclassify/sdk-python/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/ezclassify-rest-client?label=ezclassify-rest-client)](https://pypi.org/project/ezclassify-rest-client/)
[![license: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](https://pypi.org/project/ezclassify-rest-client/)

Python client library for the EzClassify REST API, installed as a Python package. It is a classification marking parser, validator and rollup with need-to-know access checks: it validates security markings and sensitivity labels, rolls up input markings, and checks who may access a marked document. It works with IC Classification and Control Markings (CAPCO), Controlled Unclassified Information (CUI), Traffic Light Protocol (TLP) 2.0, Common Vulnerability Scoring System (CVSS), or marking rules you write yourself. It needs a running EzClassify runtime. The free developer runtime includes TLP 2.0, CVSS and demo subsets of CAPCO and CUI; the full CAPCO and CUI schemes are licensed content.

Apache-licensed, with no engine or enterprise content. It contains wire models and client ergonomics. One PyPI package is provided: `ezclassify-rest-client`, which carries both the client and the wire models.

The [ezclassify/contracts](https://github.com/ezclassify/contracts) repository owns
document and wire types; EzClassify Runtime owns
marking and access evaluation. This client owns HTTP transport, response decoding, caching, and
language-native conveniences. Evaluation operations address a published Context;
health and Context discovery use the deployment endpoint.

## Supported runtimes

Python 3.11 or newer. Use a virtual environment to keep application dependencies
isolated from system packages.

## Install

```sh
pip install ezclassify-rest-client
```

Python 3.11+. The SDK ships client-only: use `EzClassifyClient` against a running REST API server.

## Quickstart

Start with the free developer runtime. It is one container that serves the
built-in Contexts, such as `tlp` and `cedar-valley`, over real HTTP, with
no license, credentials or account. Your application stays Python.

```sh
docker run --rm -p 127.0.0.1:3000:8080 ghcr.io/ezclassify/dev:1.0.0-rc.0
```

Then connect the normal client to it:

```python
from ezclassify_rest_client import connect_context

with connect_context(
    "http://localhost:3000", context_id="cedar-valley", context_version="1.0.0"
) as ctx:
    marking = ctx.scheme.process("INTERNAL").result
    print(marking.rendered, marking.valid)

    decision = ctx.access.check_by_marking("CONFIDENTIAL", {}).result
    print("granted:", decision.granted)
    for rule in decision.rules:
        print(f"  {rule.name}: {rule.granted}")
```

```text
INTERNAL True
granted: False
  Protection clearance: False
  Sensitive content permissions: True
  Permitted school: True
  Recipient organization: False
```

`cedar-valley` is a fictional school district policy for teaching, so use
synthetic markings with it. `GET /v1/ctx` on the runtime lists every built-in
Context.

### Validate, roll up, check access

Cedar Valley combines the markings on three files into one label for the packet.
The district reader has the right clearance but lacks permission to see financial information.

```python
from ezclassify_rest_client import connect_context

with connect_context(
    "http://localhost:3000", context_id="cedar-valley", context_version="1.0.0"
) as ctx:
    reading = ctx.scheme.validate("CONFIDENTIAL//FINANCIAL INFORMATION").result
    print(reading.rendered, reading.valid)  # CONFIDENTIAL//FINANCIAL INFORMATION True

    overall = ctx.scheme.aggregate(
        [
            "INTERNAL//STUDENT TRANSPORTATION SERVICES",
            "CONFIDENTIAL//FINANCIAL INFORMATION",
            "PUBLIC",
        ]
    ).result
    print(overall.rendered)  # CONFIDENTIAL//FINANCIAL INFORMATION

    decision = ctx.access.check_by_marking(
        "CONFIDENTIAL//FINANCIAL INFORMATION",
        {
            "clearance": "CONFIDENTIAL",
            "recipient_organizations": ["CEDAR_VALLEY_DISTRICT"],
        },
    ).result
    print("granted:", decision.granted)  # granted: False
```

### Swap to your runtime

The calls stay the same. Four values change: the base URL, the Context, your
application id and the caller token. Obtain them from your EzClassify runtime
administrator. A secured deployment reads the caller identity from `access_token` and Context
authorization from `context_token`; leave either out when the deployment does
not require it.

```python
import os

from ezclassify_rest_client import EzClassifyClient, RestClientCredentials

credentials = RestClientCredentials(
    access_token=os.environ["EZCLASSIFY_ACCESS_TOKEN"],
    context_token=os.environ["EZCLASSIFY_CONTEXT_TOKEN"],
)

with EzClassifyClient(
    "https://runtime.example.com", credentials=credentials
) as deployment:
    print(deployment.list_contexts())
    print(deployment.list_context_versions("cedar-valley"))
    with deployment.context("cedar-valley") as ctx:
        reading = ctx.scheme.validate("confidential").result
        print(reading.rendered, reading.valid, reading.input_was_valid)
        decision = ctx.access.check_by_marking(
            "CONFIDENTIAL", {"clearance": "INTERNAL"}
        )
        print(decision.result.granted)
```

Use any Context your runtime publishes in place of `cedar-valley`. Omit the
version to let the server choose: the context token's default, or the newest
published. Pass one, such as `"1.0.0"`, to pin it. The concrete Context version
resolved by the server is on `ctx.resolved_version`.
Operation groups are `ctx.scheme`, `ctx.guide`, `ctx.access`, `ctx.document`,
and `ctx.crosswalk`. `ctx.scheme` is the Context's primary scheme;
`ctx.schemes.get(key)` is any other scheme the Context holds. There is
intentionally no loose scheme-addressed mode.

### Naming your application

Pass the id your application is registered under in Studio as `application_id`.
The runtime counts requests per application and reports usage to Studio. The id
is not a credential and authorizes nothing; a request without one, or with an id
the deployment has not registered, is served the same way.

```python
with EzClassifyClient(
    "https://runtime.example.com",
    application_id="case-intake-portal",
) as deployment:
    with deployment.context("cedar-valley") as ctx:
        print(ctx.describe().version)
```

The client sends it as the `x-ezclassify-application-id` header on Context
routes and omits it from health probes. An id is 1 to 128 printable ASCII characters (`!` to `~`, no spaces); anything
else raises `ValueError` naming the rule before a connection is created.
`connect_context` takes the same option. When a user bearer is required, supply
it through `RestClientCredentials(access_token=...)`; the SDK does not sign
users in.

## API surface

| Operation | Surface |
|---|---|
| Context discovery and health | `deployment.list_contexts()`, `list_context_versions()`, `ping()` |
| validate / process / explain / aggregate / suggest / suggest_for_categories / scan | `ctx.scheme.*` |
| scheme concepts, categories, formats, label presets and scopes | `ctx.scheme.concepts()`, `categories()`, `formats()`, `label_presets()`, `scopes()` |
| what the Context resolves to, with declared and resolved versions | `ctx.describe()` |
| access check / requirements / rules | `ctx.access.*` |
| guide scan / evaluate / rules | `ctx.guide.*` |
| document audit / recorded guide decision / access assessment | `ctx.document.audit(...)`, `ctx.document.decide(...)` |
| directional translation, and the crosswalks the Context holds | `ctx.crosswalk.translate(...)`, `ctx.crosswalk.describe()` |

### Reading a marking and writing one

`validate` is the reader's call: displaying a marking, gating on it, storing
it, or handing its facts to an access check or a rollup. It takes the marking
as text, or as the facts a document states, and answers whether it stands once
settled (`valid`) and whether it was right as written (`input_was_valid`),
with the errors, the rendering and how recognition read it.

`process` is the author's call, for a composer or editor that helps someone
write a marking. It settles the typed text together with the facts already
chosen, and adds the corrections, the proven fix paths, a rendering for each
output named in `outputs`, and picker options for each category named in
`suggest_for`. `explain` takes the same request and returns the step-by-step
trace instead.

```python
with deployment.context("cedar-valley") as ctx:
    reading = ctx.scheme.validate("confidential").result
    print(reading.valid, reading.input_was_valid, reading.recognition)

    draft = ctx.scheme.process(
        "confidential", outputs=["default", "short"], suggest_for=["level"]
    ).result
    print(draft.renders["short"]["rendered"], draft.proposed_fixes)
    if draft.suggestions_for is not None:
        print([option.label for option in draft.suggestions_for["level"].suggestions])

    trace = ctx.scheme.explain("confidential").result
    for entry in trace.entries:
        print(entry.stage, entry.action, entry.detail)
```

`renders` holds the outputs you name and nothing else, and `suggestions_for` is
`None` unless you name categories. `suggest` answers picker options alone, and
`suggest_for_categories` answers several categories in one round trip, keyed by
category id. Errors about text the engine could not read may carry
`did_you_mean`, the ids of the concepts it may have been meant as.

`suggest` takes partial text or `assertions` containing stated facts, exactly
one input. Empty text and an empty fact list are valid inputs. `input_format`
only accompanies text, on both `suggest` and `validate`; fact inputs accept
`output_format` and `surface` without a text format.

```python
options = ctx.scheme.suggest(assertions=[], surface="classification").result
```

Assertion `source` is an open string. The SDK forwards custom labels without
assigning meaning to them. Core processing
recognizes `infer`, `default`, `context`, and `repair` with `source_rule` as
previously derived facts; other labels, including `parse`, `user` and `stated`,
remain authored input. The engine owns settling and derivation.

### Recording a guide decision

`audit` takes the document's date (`document_date`, `YYYY-MM-DD`), which a
guide's duration in years counts from, and the `actor` applying guidance, as
your application identified the person. `decide` records one person's decision
on a guide finding and answers with the audit that decision leads to.

```python
from ezclassify_rest_client import GuideActor, GuideFindingDetermination

answer = ctx.document.decide(
    document_text,
    document_date="2026-12-05",
    actor=GuideActor(id="jrivera@agency.example", name="J. Rivera, Program Analyst"),
    determination=GuideFindingDetermination(finding_id=finding_id, decision="accepted"),
)
print(answer.result.recorded)  # True only when the runtime's audit log kept it
print(answer.result.record.result)  # the marking the decision led to, or None
```

A decision on a finding the document does not hold raises
`InvalidInputError` with `detail.reason == "unknown-finding"`. The runtime's other
refusals carry `invalid-document-date`, `invalid-actor` and `invalid-reason`.
The runtime judges the actor, the document date and the reason, and
`audit` and `decide` send them as given.

The SDK sends a decision once and never resends it. A proxy or other
layer you place between the client and the runtime must not retry it either. After a timeout or any failure once the
request has left, it is unknown whether the runtime recorded the decision, so
call `decide` again only when you want a second record. `decide` raises
`TypeError` when `actor` or `determination` is `None`.

### Reading a compiled guide result

A compiled guide result, such as `determined_required_whole` on an audit,
separates what the marking's own text must carry from what the scheme writes
elsewhere. `rendered` is only the text the marking's own output writes, and it
is an empty string when the guidance requires nothing of the marking itself. A
fact the scheme writes on another declared surface, such as a record of
authority, is in `surfaces`, each entry judged as its own surface. Coverage
compares the authored marking with the marking's own facts only, and a
nomination's `proposed_rendered` follows the same rule. A fact that no output
the scheme declares can write is reported as the `fact-not-written` limitation
on the audit, and its reason names the category.

### Formats, views and surfaces

Scheme operations take their format choices as keyword arguments named after
the wire fields, and each takes only the options its request declares, so
`diff` takes `input_format` alone. `render` and `apply_preset` only produce
output, so they take `output_format` alone.

- `output_format` picks what the result is written in: a format id, or for a
  scheme that declares surfaces, a view id, a `surface/view` address, or the
  id of a form exactly one view names. Leave it out and you get the scheme's
  default. For a scheme that declares surfaces, that is each surface's default
  view for the marking's role, so a part and a whole can come back in
  different views, unless one default writes every other surface's scope
  beside its own, which is then written alone. An output you name is always
  written alone.
- `input_format` says what the text is read as: a format id, or a view id, a
  `surface/view` address or one of a view's forms. Leave it out and
  recognition works it out. `recognition.input_format` reports what the text
  was read as: the format, or for a scheme that declares surfaces, the
  `surface/view` address of the view, with `recognition.role` saying
  whether it is spelled as a whole or a part.
- `scope` narrows judgment to one scheme scope. Omit it for the complete marking.
- `role` identifies a whole or a part. Aggregate treats contributors as wholes
  unless you pass `role="part"`. The combined marking is always a whole.
- `document` supplies related markings. Passing `MarkingDocument(parts=[])`
  applies document requirements even if the document contains no parts.

### Errors and rate limits

`EzClassifyClientError` carries the HTTP status, machine-readable `code`,
structured `detail`, `request_id` and parsed `payload` when available.
Pass `on_response` to the client to receive a `ResponseInfo` for each HTTP
response, including a successful one.

An unknown body member is identified by a JSON pointer in `detail.field`.
An unknown query parameter is named in `detail.parameter`. The SDK rejects
document text containing an unpaired surrogate before sending it. That
client-side `InvalidInputError` has code `INVALID_INPUT` and
`detail.reason == "invalid-unicode"`.

The refusals you are most likely to handle are subclasses of
`EzClassifyClientError`, so catching the base class still catches them:

- `InvalidInputError`: `400` with code `INVALID_INPUT`, a request the
  operation cannot take as written.
- `BodyLimitError`: `413` with code `BODY_LIMIT`, a body larger than the
  deployment accepts.
- `WorkLimitError`: `413` with code `WORK_LIMIT`, a call that reached the
  deployment's work ceiling. It gets no answer rather than a partial one, and
  `limit` names the limit it reached, such as `input-length` or `sweep`.
- `GuideNotFoundError`: `404` with code `NOT_FOUND` and a guide resource, a guide id the
  Context does not hold, a blank one included. The client sends the id as
  given and keeps its cached answers.
- `ServiceUnavailableError`: `503`, a busy server or a Context source that is
  briefly unavailable. `retry_after` carries the `Retry-After` header's wait
  when one was sent.
- `ServerTimeoutError`: `504`, the deployment's own time limit for one
  request, not your client `timeout`.

A success the contract does not allow raises `MalformedResponseError`, a
subclass of `EzClassifyClientError` whose `path` names the member, such as
`$.result.errors[0].kind`. That covers a body that is not JSON, the wrong shape,
or one where a member the contract requires is missing, or null where null is
not allowed. Such an answer is never cached. `ValueError` is reserved for your
own arguments.

Every call finishes within the client's `timeout`, 30 seconds unless you pass
another. It is one deadline for the whole request: waiting for a connection,
connecting, sending, and reading the status, headers and the entire body. A
server that stalls or trickles its answer cannot hold a call past it. A call
that runs out raises `RequestTimeoutError`, a subclass of both
`EzClassifyClientError` and the built-in `TimeoutError`. The timeout must be a
positive, finite number of seconds; `None`, zero, a negative number or infinity
raises when the client is built. Two waits are outside it: looking up the
server's host name, which your system's resolver settings bound, and, through
an `https://` proxy to an `https://` server, a server that trickles a TLS record
can stretch one read past the deadline.

Any operation can answer `429` when the rate limiter trips. The exception
carries the wait the server asked for in `retry_after`, in seconds, from the
`Retry-After` header and otherwise from the body's `retryAfter`. A
`ServiceUnavailableError` carries the wait from the `Retry-After` header
alone. It is `None` on every other error. The client never sleeps or retries by itself. You choose
whether to wait and for how long:

```python
import time

from ezclassify_rest_client import EzClassifyClientError

try:
    reading = ctx.scheme.validate("confidential").result
except EzClassifyClientError as error:
    if error.status_code != 429 or error.retry_after is None:
        raise
    time.sleep(min(error.retry_after, 30))  # your own upper bound
    reading = ctx.scheme.validate("confidential").result
```

## Versioning

SDK `major.minor` tracks the rest-api `major.minor`; patch versions may drift. `client.engine_spec_version()` is the spec version this SDK was built against, `client.ping()` returns the live server version, and the first mismatch logs a `WARNING` on the `ezclassify_rest_client.client` logger.

## Examples

Runnable examples live in [`examples/`](examples/). The
[`llm-classify`](examples/llm-classify/) demo audits a document with the
`audit_document_markings` and `aggregate_markings` sequence and prints a
classification report. It runs against the developer runtime from the
[Quickstart](#quickstart) or against your own runtime that serves the
`cedar-valley` Context. For your own runtime, supply the credentials your
administrator issued:

```sh
cd examples/llm-classify
export EZCLASSIFY_ACCESS_TOKEN=<caller identity token>
export EZCLASSIFY_CONTEXT_TOKEN=<signed Context token>
python3 -m main --server https://runtime.example.com --file sample.txt
```

Leave the tokens out if your runtime asks for none. Add `--mcp` to spawn a
licensed, content-configured `ezclassify-mcp` runtime binary instead. The example's
README shows the report and both modes.

## Integration testing

The developer runtime from the [Quickstart](#quickstart) also evaluates access
decisions, so you can check connectivity, response handling and decision
logging without a licensed runtime. Your code decides what to log and when to
retry.

```python
from ezclassify_rest_client import connect_context, EzClassifyClientError

try:
    with connect_context(
        "http://localhost:3000", context_id="cedar-valley", context_version="1.0.0"
    ) as ctx:
        decision = ctx.access.check_by_marking("CONFIDENTIAL", {}).result
        print(
            {
                "granted": decision.granted,
                "rules": [
                    {
                        "rule": rule.rule.rule_id,
                        "granted": rule.granted,
                        "reason": rule.reason,
                    }
                    for rule in decision.rules
                ],
            }
        )
except EzClassifyClientError as error:
    print("Integration request failed", error.status_code, error)
```

The example logs the outcome and rule explanations without copying subject
attributes or credentials into the log. In your backend, derive attributes
from trusted identity data and add your application's correlation ID and
resource reference. Apply your log retention and redaction policy to returned
explanations too. A denied access decision is a successful response with
`granted: false`; handle transport or authentication failures separately.

Restart with `--scenario transient-error`, `rate-limit`, `unavailable`,
`slow-response`, `disconnected`, `malformed-json`, or `malformed-envelope` to
exercise failures on the recorded process request. Clear the client response
cache or create a new client between runs so an earlier answer does not hide
the scenario. These recordings test your integration, not the correctness of a
production authorization policy.

## Reporting issues

Issues are tracked centrally for the whole EzClassify family. File bugs and feature requests, or ask a question, at [github.com/ezclassify/ezclassify](https://github.com/ezclassify/ezclassify) (Issues and Discussions). For vulnerabilities, follow the [security policy](https://github.com/ezclassify/ezclassify/blob/main/SECURITY.md) instead.

## Links

Website and runtime access: [ezclassify.com](https://ezclassify.com) · Contributing: [CONTRIBUTING.md](CONTRIBUTING.md) · Security: [policy](https://github.com/ezclassify/ezclassify/blob/main/SECURITY.md) · Engineering standards: [STANDARDS.md](./STANDARDS.md)

## License

[Apache License 2.0](LICENSE) © EzClassify, LLC
