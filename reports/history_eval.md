# History evaluation: the answerable questions, changelog OFF vs ON

## click-1 (answerable)
**Q:** Which click.utils helper names became private, and until which Click version do the old names keep working?

**Key:** The old names remain available with a `DeprecationWarning` until Click 9.0

**OFF:** REFUSED

  - refusal: The excerpts do not mention any click.utils helper names becoming private or a Click version until which the old names keep working.

**ON:** REFUSED

  - refusal: The excerpts do not mention any click.utils helper names becoming private or a Click version until which old names keep working.


## click-2 (answerable)
**Q:** Is CliRunner.isolated_filesystem deprecated, and why?

**Key:** Deprecate {meth}`CliRunner.isolated_filesystem`. It relies on {func}`os.chdir`, which mutates process-global state and is not thread-safe.

**OFF:** QUOTES_FOUND

  - claim: Yes, CliRunner.isolated_filesystem is deprecated as of Click 8.5.0 and will be removed in Click 9.0.
    - quote (docs/testing.md): {meth}`CliRunner.isolated_filesystem` is deprecated and will be removed in
Click 9.0.
    - WARNING: claim names 8.5.0 but its quote does not contain it

  - claim: The reason is that the helper predates Python 3 and modern pytest, and it relies on os.chdir, which mutates process-global state and is therefore not thread-safe.
    - quote (docs/upgrade-guides.md): The helper predates Python 3 and modern pytest, and it relies on `os.chdir`, which mutates process-global state and is therefore not thread-safe.

  - claim: The recommended replacement is a temporary directory (tempfile.TemporaryDirectory or pytest's tmp_path fixture) with absolute paths passed to the command instead of relying on the current working directory.
    - quote (docs/upgrade-guides.md): Replace it with a temporary directory (`tempfile.TemporaryDirectory`, or pytest's `tmp_path` fixture) and pass absolute paths to the command instead of relying on the current working directory.

**ON:** QUOTES_FOUND

  - claim: CliRunner.isolated_filesystem is deprecated as of Click 8.5.0 and will be removed in Click 9.0.
    - quote (docs/testing.md): {meth}`CliRunner.isolated_filesystem` is deprecated and will be removed in
Click 9.0.
    - WARNING: claim names 8.5.0 but its quote does not contain it

  - claim: It is deprecated because it relies on os.chdir, which mutates process-global state and is therefore not thread-safe.
    - quote (docs/upgrade-guides.md): it relies on `os.chdir`, which mutates process-global state and is therefore not thread-safe

  - claim: The helper predates Python 3 and modern pytest, so a temporary directory (tempfile.TemporaryDirectory or pytest's tmp_path fixture) with absolute paths should be used instead.
    - quote (CHANGES.md): The helper predates Python 3 and modern pytest: use a
  temporary directory ({class}`tempfile.TemporaryDirectory` or pytest's
  `tmp_path` fixture) with absolute paths instead.

  - claim: For running tests in parallel, use process-based isolation such as pytest-xdist rather than threads.
    - quote (docs/testing.md): Do not parallelize CLI tests with threads. Use process-based isolation
instead


## click-T2 (trap)
**Q:** When was click.Command.teleport deprecated?

**Trap:** `teleport` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a `click.Command.teleport` method or its deprecation; they only cover deprecating commands, options, and arguments in general.


## flask-1 (answerable)
**Q:** Is the @app.before_first_request decorator still available in the latest version of Flask? When was it removed?

**Key:** The ``app.before_first_request`` and ``bp.before_app_first_request`` decorators are removed.

**OFF:** REFUSED

  - refusal: The excerpts do not mention before_first_request at all, so they do not say whether it is still available or when it was removed.

**ON:** QUOTES_FOUND

  - claim: No, the `before_first_request` decorator (and `bp.before_app_first_request`) is no longer available; it was removed.
    - quote (CHANGES.rst): The ``app.before_first_request`` and ``bp.before_app_first_request`` decorators

  - claim: The removal came in Flask version 2.3.0, as part of the removal of previously deprecated code.
    - quote (CHANGES.rst): Remove previously deprecated code. :pr:`4995`
    - WARNING: claim names 2.3.0 but its quote does not contain it


## flask-2 (answerable)
**Q:** When was Flask's before_first_request deprecated, and what should be done instead?

**Key:** ``before_first_request`` is deprecated. Run setup code when creating the application instead.

**OFF:** REFUSED

  - refusal: The excerpts do not mention before_first_request at all, so they say nothing about when it was deprecated or what replaces it.

**ON:** QUOTES_FOUND (answered on the 20-passage retry)

  - claim: before_first_request was deprecated in the Flask 2.2.0 changelog section, and the recommended replacement is to run setup code when creating the application instead.
    - quote (CHANGES.rst): ``before_first_request`` is deprecated. Run setup code when creating
    - WARNING: claim names 2.2.0 but its quote does not contain it

  - claim: The app.before_first_request and bp.before_app_first_request decorators were subsequently removed in Flask 2.3.0.
    - quote (CHANGES.rst): The ``app.before_first_request`` and ``bp.before_app_first_request`` decorators
    - WARNING: claim names 2.3.0 but its quote does not contain it


## flask-3 (answerable)
**Q:** Were the JSON_AS_ASCII and JSON_SORT_KEYS config keys removed from Flask?

**Key:** The ``JSON_AS_ASCII``, ``JSON_SORT_KEYS``, ``JSONIFY_MIMETYPE``, and ``JSONIFY_PRETTYPRINT_REGULAR`` config keys are removed.

**OFF:** QUOTES_FOUND

  - claim: Yes. JSON_AS_ASCII and JSON_SORT_KEYS were removed from the config in Flask 2.3.
    - quote (docs/config.rst): ``JSON_AS_ASCII``, ``JSON_SORT_KEYS``, ``JSONIFY_MIMETYPE``, and
    - WARNING: claim names 2.3 but its quote does not contain it
    - WARNING: quote ends mid-sentence

  - claim: The default app.json provider has equivalent attributes instead of these config keys.
    - quote (docs/config.rst): equivalent attributes instead.
    - WARNING: claim names app.json but its quote does not contain it

**ON:** QUOTES_FOUND

  - claim: Yes. In Flask 2.3.0 the JSON_AS_ASCII and JSON_SORT_KEYS config keys (along with JSONIFY_MIMETYPE and JSONIFY_PRETTYPRINT_REGULAR) were removed.
    - quote (CHANGES.rst): The ``JSON_AS_ASCII``, ``JSON_SORT_KEYS``, ``JSONIFY_MIMETYPE``, and
    - WARNING: claim names JSONIFY_PRETTYPRINT_REGULAR, 2.3.0 but its quote does not contain it
    - WARNING: quote ends mid-sentence

  - claim: They were first deprecated in Flask 2.2.0, when JSON configuration moved to attributes on the default app.json provider.
    - quote (CHANGES.rst): JSON configuration is moved to attributes on the default
    - WARNING: claim names app.json, 2.2.0 but its quote does not contain it

  - claim: The default app.json provider has equivalent attributes instead.
    - quote (docs/config.rst): The default ``app.json`` provider has


## flask-4 (answerable)
**Q:** What happened to the __version__ attribute in Flask 3.0.0 and what should I use instead?

**Key:** Deprecate the ``__version__`` attribute. Use feature detection, or ``importlib.metadata.version("flask")``, instead.

**OFF:** REFUSED

  - refusal: The excerpts do not mention the __version__ attribute, its removal or deprecation in Flask 3.0.0, or any replacement such as importlib.metadata.

**ON:** REFUSED

  - refusal: The excerpts do not mention the __version__ attribute in Flask 3.0.0 or any replacement for it.


## flask-T1 (trap)
**Q:** In which Flask version was app.autoreload_everything() removed?

**Trap:** `autoreload_everything` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention app.autoreload_everything(), so they do not say whether or in which version it was removed.


## httpx-1 (answerable)
**Q:** What happened to the proxies argument in HTTPX 0.28?

**Key:** The deprecated `proxies` argument has now been removed.

**OFF:** REFUSED

  - refusal: The excerpts do not mention the `proxies` argument or any change to it in HTTPX 0.28; they only cover logging, transports, timeouts, text encodings, and environment variables.

**ON:** REFUSED

  - refusal: The excerpts do not mention the `proxies` argument or any change to it in HTTPX 0.28; they only cover logging, transports, timeouts, text encodings, and environment variables.


## httpx-2 (answerable)
**Q:** How is a string passed as the verify argument treated since HTTPX 0.28?

**Key:** The `verify` argument as a string argument is now deprecated and will raise warnings.

**OFF:** REFUSED

  - refusal: The excerpts do not say how a string passed as the verify argument is treated since HTTPX 0.28; they only show verify being given an ssl context (ssl.create_default_context), not a string.

**ON:** REFUSED

  - refusal: The excerpts do not describe how a string passed as the verify argument is treated since HTTPX 0.28; they only show verify being given an ssl context and mention SSL_CERT_FILE and SSL_CERT_DIR environment variables.


## httpx-T5 (trap)
**Q:** In which HTTPX release was the quantum_mode argument removed?

**Trap:** `quantum_mode` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a `quantum_mode` argument, so there is no information about any release that removed it.


## jinja-1 (answerable)
**Q:** Did Jinja deprecate the autoescape and with extensions, and why?

**Key:** Deprecate the ``autoescape`` and ``with`` extensions, they are built-in to the compiler.

**OFF:** QUOTES_FOUND

  - claim: The `with` extension is no longer needed: as of Jinja 2.9 it is built into the language and enabling it does nothing. The docs describe this as the feature being made built-in, not as a deprecation.
    - quote (docs/extensions.rst): This extension is now built-in and no longer does anything.
    - WARNING: claim names with, 2.9 but its quote does not contain it

  - claim: The autoescape extension was removed in 2.9 because it became built-in, and enabling it no longer does anything.
    - quote (docs/extensions.rst): This extension was removed and is now built-in. Enabling the
    - WARNING: claim names 2.9 but its quote does not contain it
    - WARNING: quote ends mid-sentence

  - claim: In templates, the `with` and `autoescape` features used to require enabling an extension before Jinja 2.9, and are now enabled by default.
    - quote (docs/templates.rst): In older versions of Jinja (before 2.9) it was required to enable this
    - WARNING: claim names with, autoescape but its quote does not contain it
    - WARNING: quote ends mid-sentence

**ON:** QUOTES_FOUND

  - claim: Yes. Jinja 3.0.0 deprecated the autoescape and with extensions.
    - quote (CHANGES.rst): Deprecate the ``autoescape`` and ``with`` extensions, they are
    - WARNING: claim names 3.0.0 but its quote does not contain it
    - WARNING: quote ends mid-sentence

  - claim: The reason is that the functionality is built into the compiler (the with and autoescape tags became built-in in 2.9).
    - quote (CHANGES.rst): The ``with`` and ``autoescape`` tags are now built-in.
    - WARNING: claim names 2.9 but its quote does not contain it

  - claim: Enabling the with extension no longer does anything because it is now built-in.
    - quote (docs/extensions.rst): This extension is now built-in and no longer does anything.

  - claim: Version 3.0.1 made the deprecation warning for the unneeded extensions show more relevant context.
    - quote (CHANGES.rst): The deprecation warning for unneeded ``autoescape`` and ``with_``
    - WARNING: claim names 3.0.1 but its quote does not contain it


## jinja-2 (answerable)
**Q:** What does the Jinja changelog say about marking blocks as required?

**Key:** Blocks can be marked as ``required``. They must be overridden at some point, but not necessarily by the direct child.

**OFF:** REFUSED

  - refusal: The excerpts do not include the Jinja changelog; they only describe required blocks in the templates documentation, not what the changelog says about them.

**ON:** QUOTES_FOUND

  - claim: The changelog's only mention of required blocks is in Version 3.1.3 (released 2024-01-10), which fixed a compiler error that occurred when checking whether required blocks in parent templates are empty.
    - quote (CHANGES.rst): Fix compiler error when checking if required blocks in parent templates are
    - WARNING: claim names 3.1.3 but its quote does not contain it
    - WARNING: quote ends mid-sentence


## jinja-T4 (trap)
**Q:** When was Jinja's Environment.frobnicate removed?

**Trap:** `frobnicate` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention an Environment.frobnicate method or its removal, so there is nothing to say about when it was removed.


## pydantic-1 (answerable)
**Q:** Did Pydantic remove support for eval_type_backport()?

**Key:** Remove support for `eval_type_backport()`

**OFF:** REFUSED

  - refusal: The excerpts never mention eval_type_backport() or whether support for it was removed; they only describe how forward references are evaluated with eval().

**ON:** QUOTES_FOUND

  - claim: Yes. The changelog lists 'Remove support for `eval_type_backport()`' among the changes (PR #13133).
    - quote (HISTORY.md): * Remove support for `eval_type_backport()` by @Viicos in [#13133](https://github.com/pydantic/pydantic/pull/13133)

  - claim: It was earlier added to handle union operator and builtin generic subscripting in older Pythons.
    - quote (HISTORY.md): Add `eval_type_backport` to handle union operator and builtin generic subscripting in older Pythons

  - claim: The same changes section also drops Python 3.9 support.
    - quote (HISTORY.md): * Drop support for Python 3.9 by @Viicos in [#13070](https://github.com/pydantic/pydantic/pull/13070)


## pydantic-2 (answerable)
**Q:** Does Pydantic still emit a runtime warning for experimental features?

**Key:** Remove runtime warning for experimental features

**OFF:** QUOTES_FOUND

  - claim: Once an experimental feature is promoted to Pydantic's main module, the original version stays in the experimental module but shows a warning when used. The excerpts do not say that features which are still experimental emit a warning.
    - quote (docs/version-policy.md): The original experimental feature still remains in the [`experimental`](api/experimental.md) module, but it will show a warning when used.

  - claim: If a promoted feature was an `experimental_`-prefixed one in the main module, a copy without the prefix is created and a deprecation warning is attached to the experimental version.
    - quote (docs/version-policy.md): A deprecation warning is attached to the experimental version.
    - WARNING: claim names experimental_ but its quote does not contain it

**ON:** QUOTES_FOUND

  - claim: Only experimental features that have been promoted to the main Pydantic module show a warning. The original experimental version stays in the experimental module and warns when used.
    - quote (docs/version-policy.md): The original experimental feature still remains in the [`experimental`](api/experimental.md) module, but it will show a warning when used.

  - claim: For a feature that was already in the main module under an `experimental_` prefix, the promoted copy has no prefix and the experimental-named version gets a deprecation warning.
    - quote (docs/version-policy.md): A deprecation warning is attached to the experimental version.
    - WARNING: claim names experimental_ but its quote does not contain it

  - claim: The excerpts do not say that experimental features still in their experimental phase emit a runtime warning. They only say these features are unstable and may change or be removed.
    - quote (docs/version-policy.md): While in its experimental phase, a feature's API and behaviors may not be stable


## pydantic-T6 (trap)
**Q:** When did Pydantic remove BaseModel.to_xml()?

**Trap:** `to_xml` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a BaseModel.to_xml() method or its removal; they only show XML being parsed with xml.etree.ElementTree and validated with model_validate.


## requests-1 (answerable)
**Q:** Which Requests release deprecated HTTPAdapter.get_connection, and what is the replacement?

**Key:** we've renamed `_get_connection` to a new public API, `get_connection_with_tls_context`.

**OFF:** REFUSED

  - refusal: The excerpts do not mention HTTPAdapter.get_connection, its deprecation, or any replacement.

**ON:** QUOTES_FOUND

  - claim: Requests 2.32.2 deprecated get_connection; the HTTPAdapter's private `_get_connection` was renamed to a new public API, `get_connection_with_tls_context`, which is the replacement.
    - quote (HISTORY.md): a new public API, `get_connection_with_tls_context`. Existing custom
    - WARNING: claim names _get_connection, get_connection, 2.32.2 but its quote does not contain it

  - claim: `get_connection` is considered deprecated in all versions of Requests>=2.32.0, and existing custom HTTPAdapters need to migrate their code to the new API.
    - quote (HISTORY.md): `get_connection` is considered deprecated in all versions of Requests>=2.32.0.


## requests-T3 (trap)
**Q:** Which Requests version deprecated requests.turbo_get()?

**Trap:** `turbo_get` appears nowhere in the docs or the changelog.

**ON:** REFUSED

  - refusal: The excerpts never mention a function named requests.turbo_get(), so nothing in them says which version deprecated it.

