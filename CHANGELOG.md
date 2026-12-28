# Changelog

All notable changes to the EzClassify Python SDK are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0-rc.0]

`ezclassify-rest-client` is the Python client for the EzClassify REST API. It needs
Python 3.11 or newer.

With it an application can validate a marking, combine several markings into
one, scan text with a guide, translate between schemes, and check whether a
person may read marked content.

```sh
pip install ezclassify-rest-client==1.0.0rc0
```

To try it, start the Developer Runtime. It needs no license file and serves
built-in sample rules:

```sh
docker run --rm -p 127.0.0.1:3000:8080 ghcr.io/ezclassify/dev:1.0.0-rc.0
```

Documentation: [Python Client](https://ezclassify.com/docs/sdk-clients/python)

Things to know:

- The client contains no engine. It needs a running EzClassify Runtime.
- An access check on a marking that is not valid raises an error instead of
  returning a decision. Withhold the content when it does.

## [1.0.0]

The first official release. An Apache-licensed HTTP client for a licensed
EzClassify REST runtime, published as one PyPI package,
`ezclassify-rest-client`. It contains wire models and client ergonomics, not the proprietary engine or enterprise content.
It includes recording a person's decision on a guide finding with `ctx.document.decide`.
