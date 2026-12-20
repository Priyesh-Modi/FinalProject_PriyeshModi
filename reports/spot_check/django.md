# Spot check: django

## django-15 (answerable)
**Q:** Why are request objects handed to views as arguments instead of being read from a global?

**Key sentence (from the docs):** This makes it light, clean and easy to test views by passing in "fake" request objects.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Django passes the request object directly to the view function, rather than having the view read request data from a global variable.
  - quote (docs/misc/design-philosophies.txt): The object should be passed directly to a view
function, rather than the view function having to access the request data from
a global variable.

- **Claim:** Passing the request in as an argument makes views light, clean and easy to test, because you can pass in "fake" request objects.
  - quote (docs/misc/design-philosophies.txt): This makes it light, clean and easy to test views by passing
in "fake" request objects.


## django-09 (answerable)
**Q:** What can go wrong if the real database schema and Django's migration state diverge, and which commands help verify custom operations?

**Key sentence (from the docs):** If the actual state of the database and Django's view of the state get out of sync, this can break the migration framework, even leading to data loss.

**Key chunk rank in retrieval:** 3

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** If the real database state and Django's view of the migration state get out of sync, the migration framework can break, potentially even leading to data loss.
  - quote (docs/ref/migration-operations.txt): If the actual state of the database and Django's view of the state get out of
sync, this can break the migration framework, even leading to data loss.

- **Claim:** You can use sqlmigrate and dbshell to check your database operations.
  - quote (docs/ref/migration-operations.txt): You can use :djadmin:`sqlmigrate` and :djadmin:`dbshell` to check
your database operations.

- **Claim:** You can use makemigrations, especially with --dry-run, to check your state operations.
  - quote (docs/ref/migration-operations.txt): You can use :djadmin:`makemigrations`, especially
with :option:`--dry-run<makemigrations --dry-run>`, to check your state
operations.


## django-11 (answerable)
**Q:** Which queryset method lets me choose how related objects and deferred fields get loaded lazily, for example batching them across peers?

**Key sentence (from the docs):** Returns a ``QuerySet`` that sets the given fetch mode for all model instances created by this ``QuerySet``.

**Key chunk rank in retrieval:** 2

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** QuerySet.fetch_mode() sets the fetch mode for all model instances created by the QuerySet, controlling on-demand loading of fields such as foreign keys and deferred fields.
  - quote (docs/ref/models/querysets.txt): Returns a ``QuerySet`` that sets the given fetch mode for all model instances
  - WARNING: claim names QuerySet.fetch_mode, fetch_mode but its quote does not contain it

- **Claim:** FETCH_PEERS is the mode that batch-loads related objects on first access.
  - quote (docs/ref/models/querysets.txt): batch-load all related objects on first access:
  - WARNING: claim names FETCH_PEERS but its quote does not contain it
  - WARNING: quote ends mid-sentence

- **Claim:** Fetch modes apply to deferred fields (from defer() or only()), as well as foreign keys, one-to-one fields and generic relations.
  - quote (docs/topics/db/fetch-modes.txt): Fields deferred with :meth:`.QuerySet.defer` or :meth:`.QuerySet.only`


## django-04 (answerable)
**Q:** How can I stop the template engine from automatically invoking a callable variable?

**Key sentence (from the docs):** To do so, set a ``do_not_call_in_templates`` attribute on the callable with the value ``True``.

**Key chunk rank in retrieval:** 2

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Set a `do_not_call_in_templates` attribute to `True` on the callable; the template system then treats the variable as not callable, so it is left uncalled (and you can still access its attributes).
  - quote (docs/ref/templates/api.txt): set a ``do_not_call_in_templates`` attribute on the
  callable with the value ``True``.

- **Claim:** The template system then acts as if the variable is not callable.
  - quote (docs/ref/templates/api.txt): The template system then will act as
  if your variable is not callable


## django-05 (answerable)
**Q:** Why doesn't Django build a separate test database for a replica when running tests with multiple databases?

**Key sentence (from the docs):** However, the ``replica`` database has been configured as a test mirror (using the :setting:`MIRROR <TEST_MIRROR>` test setting), indicating that under testing, ``replica`` should be treated as a mirror of ``default``.

**Key chunk rank in retrieval:** 3

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** A database configured with the MIRROR test setting is treated as a mirror of another database during testing, so Django does not create a separate test database for it.
  - quote (docs/topics/testing/advanced.txt): the ``replica``
database has been configured as a test mirror (using the
:setting:`MIRROR <TEST_MIRROR>` test setting), indicating that under
testing, ``replica`` should be treated as a mirror of ``default``.

- **Claim:** Instead of creating a test replica, Django redirects the replica connection to point at default, so writes to default appear on replica because they are the same database.
  - quote (docs/topics/testing/advanced.txt): a test version of ``replica``
will *not* be created. Instead the connection to ``replica``
will be redirected to point at ``default``.

- **Claim:** Independent test databases would have no replication between them, so data written to the primary would not be visible on the replica; mirroring compensates for this.
  - quote (docs/topics/testing/advanced.txt): When the test databases are created, there won't be any replication,
and as a result, data created on the primary won't be seen on the
replica.

- **Claim:** Because mirroring depends on transactions, tests must use TransactionTestCase rather than TestCase.
  - quote (docs/topics/testing/advanced.txt): As this depends on transactions, the tests must use
:class:`~django.test.TransactionTestCase` instead of
:class:`~django.test.TestCase`.


## django-10 (answerable)
**Q:** What template filename does ListView look for by default, and where does the suffix portion come from?

**Key sentence (from the docs):** As with :class:`~django.views.generic.detail.SingleObjectTemplateResponseMixin` above, this overrides :meth:`~django.views.generic.list.MultipleObjectTemplateResponseMixin.get_template_names` to provide a range of options, with the most commonly-used being ``<app_label>/<model_name>_list.html``, with the ``_list`` part again being taken from the :attr:`~django.views.generic.list.MultipleObjectTemplateResponseMixin.template_name_suffix` attribute.

**Key chunk rank in retrieval:** 3

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** ListView's most commonly used default template name is <app_label>/<model_name>_list.html.
  - quote (docs/topics/class-based-views/mixins.txt): ``<app_label>/<model_name>_list.html``, with the ``_list`` part again
  - WARNING: claim names ListView but its quote does not contain it

- **Claim:** The _list suffix comes from the template_name_suffix attribute of MultipleObjectTemplateResponseMixin.
  - quote (docs/topics/class-based-views/mixins.txt): being taken from the
:attr:`~django.views.generic.list.MultipleObjectTemplateResponseMixin.template_name_suffix`
attribute.


## django-14 (answerable)
**Q:** Why is caching whole pages risky when a CSP nonce is used in the response?

**Key sentence (from the docs):** Serving cached responses with previously generated nonces may result in reuse across users and requests.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Nonces must be unique per request, so serving a cached full-page response reuses previously generated nonces across users and requests.
  - quote (docs/ref/csp.txt): Serving
cached responses with previously generated nonces may result in reuse across
users and requests.

- **Claim:** Even though a cached response may still appear to work because the header and HTML nonces match, reusing the nonce defeats its purpose and weakens security.
  - quote (docs/ref/csp.txt): reuse defeats the purpose of
the nonce and weakens security.

- **Claim:** To avoid this, do not cache full responses that include the nonce.
  - quote (docs/ref/csp.txt): Avoid caching full responses that include ``{{ csp_nonce }}`` or
  :ttag:`csp_nonce_attr`.


## django-03 (answerable)
**Q:** What is the full file path for the polls index template in the tutorial, and how do I reference it from code?

**Key sentence (from the docs):** In other words, your template should be at ``polls/templates/polls/index.html``.

**Key chunk rank in retrieval:** 11

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** The polls index template lives at polls/templates/polls/index.html inside the app.
  - quote (docs/intro/tutorial03.txt): :caption: ``polls/templates/polls/index.html``

- **Claim:** From code you reference it by its path relative to the templates directory, "polls/index.html", by loading it with loader.get_template.
  - quote (docs/intro/tutorial03.txt): template = loader.get_template("polls/index.html")


## django-T1 (trap)
**Q:** How do I use Django's QuerySet.bulk_vanish() method?

**Trap (nonexistent_api):** the docs never mention `bulk_vanish`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts do not mention any QuerySet.bulk_vanish() method; they only cover bulk_create, bulk_update, and related bulk operations.


## django-T2 (trap)
**Q:** How do I configure a Fastify route schema in Django?

**Trap (wrong_library):** the docs never mention `route schema`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts cover Django FAQs (models, help, admin, usage, migrations) and say nothing about Fastify or configuring Fastify route schemas, which is a separate framework.

