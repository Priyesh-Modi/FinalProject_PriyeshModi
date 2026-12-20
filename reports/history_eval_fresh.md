# History evaluation: the answerable questions, changelog OFF vs ON

## attrs-1 (answerable)
**Q:** Is the attrs.validators.provides validator deprecated, and when will it be removed?

**Key:** The support for *zope-interface* via the `attrs.validators.provides` validator is now deprecated and will be removed in, or after, April 2024.

**OFF:** REFUSED

  - refusal: The excerpts do not mention an attrs.validators.provides validator, its deprecation status, or any removal timeline.

**ON:** QUOTES_FOUND

  - claim: Support for zope-interface via attrs.validators.provides was deprecated, with removal announced for in, or after, April 2024.
    - quote (CHANGELOG.md): The support for *zope-interface* via the `attrs.validators.provides` validator is now deprecated and will be removed in, or after, April 2024.

  - claim: In the pinned version, the validator has actually been removed, so it is no longer merely deprecated.
    - quote (CHANGELOG.md): `attrs.validators.provides()` has been removed.
    - WARNING: claim shares few content words with its quote (overlap 0.12); the quote may not be about the claim


## attrs-2 (answerable)
**Q:** What is attr.assoc() deprecated in favor of?

**Key:** `attr.assoc()` is now deprecated in favor of `attr.evolve()` and will stop working in 2018.

**OFF:** REFUSED

  - refusal: The excerpts list `attr.assoc` but never say what it is deprecated in favor of, and they don't state that it's deprecated at all.

**ON:** QUOTES_FOUND

  - claim: attr.assoc() is deprecated in favor of attr.evolve().
    - quote (CHANGELOG.md): `attr.assoc()` is now deprecated in favor of `attr.evolve()` and will stop working in 2018.


## attrs-T1 (trap)
**Q:** In which attrs release was attr.turbo() removed?

**Trap:** `turbo` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention an `attr.turbo()` API or its removal, so no release can be identified.


## httpx-1 (answerable)
**Q:** Are Headers.getlist() and QueryParams.getlist() still recommended in HTTPX?

**Key:** The multidict methods `Headers.getlist()` and `QueryParams.getlist()` are deprecated in favour of more consistent `.get_list()` variants.

**OFF:** REFUSED

  - refusal: The excerpts do not mention Headers.getlist() or QueryParams.getlist() at all, so they cannot say whether those methods are still recommended.

**ON:** QUOTES_FOUND

  - claim: No. Headers.getlist() was first deprecated in favour of Headers.get_list(), and it has since been fully removed.
    - quote (CHANGELOG.md): The `Headers.getlist()` method had previously been deprecated in favour of `Headers.get_list()`. It is now fully removed.

  - claim: No. QueryParams.getlist() was likewise deprecated in favour of QueryParams.get_list(), and it has also been fully removed.
    - quote (CHANGELOG.md): The `QueryParams.getlist()` method had previously been deprecated in favour of `QueryParams.get_list()`. It is now fully removed.


## httpx-2 (answerable)
**Q:** What replaced the dispatch argument on the HTTPX client?

**Key:** Drop `dispatch=...`` on client, which has been replaced by `transport=...``

**OFF:** REFUSED

  - refusal: The excerpts never mention a `dispatch` argument or say it was replaced; they only show that `Client` accepts a `transport` argument, without linking it to `dispatch`.

**ON:** QUOTES_FOUND

  - claim: The `dispatch=...` argument on the client was dropped and replaced by `transport=...` (per the 0.14.0 changelog).
    - quote (CHANGELOG.md): Drop `dispatch=...`` on client, which has been replaced by `transport=...``
    - WARNING: claim names 0.14.0 but its quote does not contain it


## poetry-1 (answerable)
**Q:** What happened to poetry install --sync?

**Key:** Deprecate `poetry install --sync` in favor of `poetry sync`

**OFF:** QUOTES_FOUND

  - claim: The `--sync` option of `poetry install` is deprecated; `poetry sync` should be used instead.
    - quote (docs/cli.md): * `--sync`: Synchronize the environment with the locked packages and the specified groups. (**Deprecated**, use `poetry sync` instead)
    - WARNING: claim names poetry install but its quote does not contain it

  - claim: The `poetry sync` command keeps the environment in sync with poetry.lock and, like install, additionally removes packages not tracked in the lock file.
    - quote (docs/cli.md): It is similar to `poetry install` but it additionally removes packages that are not tracked in the lock file.
    - WARNING: claim names poetry sync but its quote does not contain it

**ON:** QUOTES_FOUND

  - claim: The `--sync` option was added to `poetry install` to synchronize the environment with the lock file.
    - quote (CHANGELOG.md): The `install` command now supports a `--sync` option to synchronize the environment with the lock file.
    - WARNING: claim names poetry install but its quote does not contain it

  - claim: A dedicated `poetry sync` command was added as the replacement for `poetry install --sync`.
    - quote (CHANGELOG.md): Add a `poetry sync` command as replacement of `poetry install --sync`

  - claim: The `--sync` option on `install` is now marked deprecated; the docs say to use `poetry sync` instead.
    - quote (docs/cli.md): Synchronize the environment with the locked packages and the specified groups. (**Deprecated**, use `poetry sync` instead)
    - WARNING: claim names install but its quote does not contain it

  - claim: `poetry sync` is similar to `poetry install` but additionally removes packages not tracked in the lock file.
    - quote (docs/cli.md): It is similar to `poetry install` but it additionally removes packages that are not tracked in the lock file.
    - WARNING: claim names poetry sync but its quote does not contain it


## poetry-T3 (trap)
**Q:** Which Poetry release removed the poetry cloudsync command?

**Trap:** `cloudsync` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a `cloudsync` command or any release that removed it.


## requests-1 (answerable)
**Q:** Did Requests ever remove its generator for chunked transfer encoding?

**Key:** Remove redundant generator for chunked transfer encoding

**OFF:** REFUSED

  - refusal: The excerpts only show that chunk-encoded requests are sent by passing a generator or iterator as the body, and say nothing about that feature ever being removed or about its history.

**ON:** QUOTES_FOUND

  - claim: Yes. Requests 0.11.0 (2012-03-14) removed the redundant generator for chunked transfer encoding.
    - quote (HISTORY.md): Remove redundant generator for chunked transfer encoding
    - WARNING: claim names 0.11.0 but its quote does not contain it


## requests-T5 (trap)
**Q:** Which Requests version deprecated requests.warp()?

**Trap:** `requests.warp` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a function named requests.warp(), so they do not say which version deprecated it.


## rich-1 (answerable)
**Q:** Was the height parameter of Rich's Layout class removed?

**Key:** Remove unused height parameter in `Layout` class

**OFF:** REFUSED

  - refusal: The excerpts describe Layout's size, ratio, minimum_size and visible options but never mention a height parameter or its removal, so they do not say whether it was removed.

**ON:** QUOTES_FOUND (answered on the 20-passage retry)

  - claim: A 'height' parameter was added to the Layout class in an earlier release.
    - quote (CHANGELOG.md): - Added height parameter to Layout

  - claim: A later release removed the unused height parameter from the Layout class, so yes, it was removed.
    - quote (CHANGELOG.md): - Remove unused height parameter in `Layout` class https://github.com/Textualize/rich/pull/2540


## rich-T2 (trap)
**Q:** When was Console.teleport deprecated in Rich?

**Trap:** `teleport` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a Console.teleport method or any deprecation of it, so there is no deprecation date to report.


## starlette-1 (answerable)
**Q:** Was the allow_redirects argument removed from Starlette's TestClient?

**Key:** Remove deprecated `allow_redirects` argument from `TestClient`

**OFF:** REFUSED

  - refusal: The excerpts never mention an `allow_redirects` argument or its removal from TestClient, so they do not say whether it was removed.

**ON:** QUOTES_FOUND

  - claim: Yes. The changelog lists the deprecated `allow_redirects` argument under Removed for `TestClient`.
    - quote (CHANGELOG.md): Remove deprecated `allow_redirects` argument from `TestClient`


## starlette-2 (answerable)
**Q:** Is the TemplateResponse(name, context) signature still supported in Starlette's Jinja2Templates?

**Key:** Remove deprecated `TemplateResponse(name, context)` signature from `Jinja2Templates`.

**OFF:** REFUSED

  - refusal: The excerpts only show the `templates.TemplateResponse(request, 'index.html')` form and never say whether the older `TemplateResponse(name, context)` signature is still supported, deprecated or removed.

**ON:** QUOTES_FOUND

  - claim: No. The deprecated TemplateResponse(name, context) signature has been removed from Jinja2Templates; the replacement is TemplateResponse(request, name, ...).
    - quote (CHANGELOG.md): Remove deprecated `TemplateResponse(name, context)` signature from `Jinja2Templates`.

  - claim: The documented usage passes the request as the first argument to TemplateResponse.
    - quote (docs/templates.md): return templates.TemplateResponse(request, 'index.html')


## starlette-3 (answerable)
**Q:** Does Starlette still have the @app.websocket_route() decorator?

**Key:** Remove `@app.websocket_route()` decorator from `Starlette` and `Router`.

**OFF:** REFUSED

  - refusal: The excerpts show WebSocketRoute registered via the routes list, but never mention an @app.websocket_route() decorator, so they do not say whether it still exists.

**ON:** QUOTES_FOUND

  - claim: No, the @app.websocket_route() decorator has been removed from Starlette and Router; WebSocketRoute should be used in the routes parameter instead.
    - quote (CHANGELOG.md): Remove `@app.websocket_route()` decorator from `Starlette` and `Router`.
    - WARNING: claim names WebSocketRoute but its quote does not contain it


## starlette-T6 (trap)
**Q:** When did Starlette remove Starlette.hyperdrive?

**Trap:** `hyperdrive` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a `Starlette.hyperdrive` attribute or its removal; the changelog only lists removals such as `on_startup`, `on_event()`, and `@app.route()`.


## werkzeug-1 (answerable)
**Q:** Is the werkzeug.server.shutdown function of the development server deprecated?

**Key:** Deprecate the ``environ["werkzeug.server.shutdown"]`` function that is available when running the development server.

**OFF:** REFUSED

  - refusal: The excerpts never mention a werkzeug.server.shutdown function or its deprecation status, so they cannot answer whether it is deprecated.

**ON:** QUOTES_FOUND

  - claim: Yes. The `environ["werkzeug.server.shutdown"]` function available when running the development server was deprecated in Werkzeug 2.0.0.
    - quote (CHANGES.rst): Deprecate the ``environ["werkzeug.server.shutdown"]`` function
    - WARNING: claim names 2.0.0 but its quote does not contain it


## werkzeug-2 (answerable)
**Q:** Are make_line_iter and make_chunk_iter in werkzeug.wsgi deprecated?

**Key:** Deprecate ``werkzeug.wsgi.make_line_iter`` and ``make_chunk_iter``.

**OFF:** REFUSED

  - refusal: The excerpts list the werkzeug.wsgi helpers (ClosingIterator, FileWrapper, LimitedStream, wrap_file, get_host, etc.) but never mention make_line_iter or make_chunk_iter, so their deprecation status cannot be determined.

**ON:** QUOTES_FOUND

  - claim: Yes. Werkzeug 2.3.0 deprecated both werkzeug.wsgi.make_line_iter and make_chunk_iter.
    - quote (CHANGES.rst): Deprecate ``werkzeug.wsgi.make_line_iter`` and ``make_chunk_iter``. :pr:`2613`
    - WARNING: claim names 2.3.0 but its quote does not contain it


## werkzeug-T4 (trap)
**Q:** When was Request.quantum_stream removed from Werkzeug?

**Trap:** `quantum_stream` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a `Request.quantum_stream` attribute or its removal, so there is nothing to say about when it was removed.

