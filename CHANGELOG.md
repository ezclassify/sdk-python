# Changelog

All notable changes to the EzClassify Python SDK are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0-rc.0]

`ezclassify-rest-client` is the Python client for the EzClassify REST API, with its
wire models. It contains no engine: the server makes every marking and access
decision.

- Pass assertions on unchanged. `refused` is true on every assertion in the result
  for a marking that was not valid or was not read completely. An access check given
  one raises an error instead of returning a decision.
- `left_out` on the explanation of a combined marking lists the concepts that were
  left out of the result.
- `phrases` on a format view lists, as dictionaries, the values a format writes
  together under a name or written form of their own, with the text it writes.

All three fields are `None` when the server sends no value.

## [1.0.0]

The first official release. An Apache-licensed HTTP client for a licensed
EzClassify REST runtime, published as one PyPI package,
`ezclassify-rest-client`. It contains wire models and client ergonomics, not the proprietary engine or enterprise content.
It includes recording a person's decision on a guide finding with `ctx.document.decide`.
