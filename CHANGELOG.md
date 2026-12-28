# Changelog

All notable changes to the EzClassify Python SDK are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0-rc.1]

Release candidate of `ezclassify-rest-client`, the Python client and models for the
EzClassify REST API.

- `refused` is true on every assertion in the result for a marking that was not
  valid or was not read completely. Pass assertions on unchanged so the mark stays
  with them. An access check given one raises an error instead of returning a
  decision.
- `left_out` on the explanation of a combined marking lists the concepts that were
  left out of the result.
- `phrases` on a format view lists, as dictionaries, the values a format writes
  together under a name or written form of their own, with the text it writes.

All three fields are optional and default to `None`.

## [1.0.0-rc.0]

First release candidate of `ezclassify-rest-client`. The package provides
a Python client and wire models for the EzClassify REST API.

## [1.0.0]

The first public release. An Apache-licensed HTTP client for a licensed
EzClassify REST runtime, published as one PyPI package,
`ezclassify-rest-client`. It contains wire models and client ergonomics, not the proprietary engine or enterprise content.
It includes recording a person's decision on a guide finding with `ctx.document.decide`.
