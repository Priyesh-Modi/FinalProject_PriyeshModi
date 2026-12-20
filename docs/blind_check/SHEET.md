# Blind check: does each quote support its claim?

You are checking what a citing tool prints. For every claim below the tool showed the quote underneath it. **Rate each claim by reading only its quote.** Do not look the answer up in the docs and do not open `data/eval/blind_check_key.json` until you have rated everything.

- **Y** = everything the claim says is in the quote (it may rephrase; it may not add anything)
- **P** = the quote supports the gist, but the claim adds a name, number, reason or detail that the quote does not contain
- **N** = the quote does not support the claim (off topic, or says something else)

Put your rating next to each claim id in `data/eval/blind_check_responses.txt` (replace the `?`). Use `-` to skip one you cannot judge. 45 claims in 20 answers; allow 25 to 40 minutes. Some answers may be deliberately broken.


## A01  (django)
**Question:** Which queryset method lets me choose how related objects and deferred fields get loaded lazily, for example batching them across peers?

**A01.1 Claim:** QuerySet.fetch_mode() sets the fetch mode for all model instances created by the QuerySet, controlling on-demand loading of fields such as foreign keys and deferred fields.
> Returns a ``QuerySet`` that sets the given fetch mode for all model instances
*(source: docs/ref/models/querysets.txt)*

**A01.2 Claim:** FETCH_PEERS is the mode that batch-loads related objects on first access.
> batch-load all related objects on first access:
*(source: docs/ref/models/querysets.txt)*

**A01.3 Claim:** Fetch modes apply to deferred fields (from defer() or only()), as well as foreign keys, one-to-one fields and generic relations.
> Fields deferred with :meth:`.QuerySet.defer` or :meth:`.QuerySet.only`
*(source: docs/topics/db/fetch-modes.txt)*


## A02  (fastify)
**Question:** Which encapsulated contexts can use the bearer authentication plugin in the decorator scoping example?

**A02.1 Claim:** Only the authenticatedContext has access to the @fastify/bearer-auth plugin; the publicContext and grandchildContext do not.
> Without `as const`, TypeScript may widen schema values such as `type: 'object'`
*(source: docs/Reference/Type-Providers.md)*


## A03  (django)
**Question:** How can I stop the template engine from automatically invoking a callable variable?

**A03.1 Claim:** Set a `do_not_call_in_templates` attribute to `True` on the callable; the template system then treats the variable as not callable, so it is left uncalled (and you can still access its attributes).
> Instead, you'll need to separate the
loop condition from accessing the results
*(source: docs/guide/coroutines.rst)*

**A03.2 Claim:** The template system then acts as if the variable is not callable.
> The template system then will act as
  if your variable is not callable
*(source: docs/ref/templates/api.txt)*


## A04  (tornado)
**Question:** Are URL-routing redirect handlers temporary or permanent out of the box, and how do I make one temporary?

**A04.1 Claim:** RedirectHandler, used in the routing table, issues permanent redirects by default (unlike RequestHandler.redirect, which defaults to temporary).
> `.RedirectHandler` uses permanent
redirects by default.
*(source: docs/guide/structure.rst)*

**A04.2 Claim:** To make a RedirectHandler send a temporary redirect, add permanent=False to its initialization arguments.
> To send a temporary redirect with a `.RedirectHandler`, add
``permanent=False`` to the `.RedirectHandler` initialization arguments.
*(source: docs/guide/structure.rst)*


## A05  (mdbook)
**Question:** Which keyboard keys open the search box in a rendered book?

**A05.1 Claim:** Pressing the / key or the S key on the keyboard opens the search input box in a rendered book (the search icon in the menu bar also opens it).
> pressing the <kbd>/</kbd> or <kbd>S</kbd> key on the keyboard will open an input box for entering search terms
*(source: guide/src/guide/reading.md)*


## A06  (django)
**Question:** Why is caching whole pages risky when a CSP nonce is used in the response?

**A06.1 Claim:** Nonces must be unique per request, so serving a cached full-page response reuses previously generated nonces across users and requests.
> Serving
cached responses with previously generated nonces may result in reuse across
users and requests.
*(source: docs/ref/csp.txt)*

**A06.2 Claim:** Even though a cached response may still appear to work because the header and HTML nonces match, reusing the nonce defeats its purpose and weakens security.
> reuse defeats the purpose of
the nonce and weakens security.
*(source: docs/ref/csp.txt)*

**A06.3 Claim:** To avoid this, do not cache full responses that include the nonce.
> Avoid caching full responses that include ``{{ csp_nonce }}`` or
  :ttag:`csp_nonce_attr`.
*(source: docs/ref/csp.txt)*


## A07  (fastify)
**Question:** Which tool in the benchmarking setup is the Node-based HTTP/1.1 load tester?

**A07.1 Claim:** Autocannon is the HTTP/1.1 benchmarking tool written in Node used in Fastify's benchmarking setup.
> [Autocannon](https://github.com/mcollina/autocannon): An HTTP/1.1 benchmarking
*(source: docs/Guides/Benchmarking.md)*


## A08  (tornado)
**Question:** What is the maximum response size the HTTP client accepts by default, and is it checked before or after decompressing?

**A08.1 Claim:** The HTTP client accepts response bodies up to 100MB by default (max_body_size).
> ``max_body_size`` (default 100MB) is the largest response body that the
*(source: docs/httpclient.rst)*

**A08.2 Claim:** The limit is measured after decompression, so a compressed response cannot expand past it.
> client will accept, measured after decompression so that a compressed
*(source: docs/httpclient.rst)*

**A08.3 Claim:** The limit applies whether or not a streaming_callback is used.
> whether or not a ``streaming_callback`` is used; raise it to retrieve
*(source: docs/httpclient.rst)*


## A09  (tornado)
**Question:** Where did the Tornado framework originate?

**A09.1 Claim:** Tornado was originally developed at FriendFeed.
> mdBook passes two arguments to the process: the first argument is the string `supports` and the second argument is the renderer name.
*(source: guide/src/for_developers/preprocessors.md)*


## A10  (tornado)
**Question:** How should the OpenID and OAuth mixin classes be adapted to work with a specific provider?

**A10.1 Claim:** The OpenID and OAuth classes are generic protocol implementations that generally need to be subclassed to be used with any particular site.
> They will
   generally need to be subclassed to use them with any particular site.
*(source: docs/auth.rst)*

**A10.2 Claim:** The amount of customization varies, but in most cases overriding the class attributes (whose names begin with underscores for historical reasons) is sufficient.
> overriding the class attributes (which are named beginning with
   underscores for historical reasons) should be sufficient.
*(source: docs/auth.rst)*


## A11  (mdbook)
**Question:** Where do I report bugs or request features for mdBook?

**A11.1 Claim:** Bugs and feature requests for mdBook can be posted on the GitHub issue tracker.
> issues and feature requests can be posted on
the [GitHub issue tracker](https://github.com/rust-lang/mdBook/issues)
*(source: guide/src/README.md)*


## A12  (fastify)
**Question:** Why does a catch-all or top-level param route get hit by the browser's icon request, and how can I avoid it?

**A12.1 Claim:** Static routes are checked first, but non-static requests fall through to dynamic routes when no static route matches, so root-level parametric routes (like /:param) or wildcard routes (like /*) match automatic browser requests such as /favicon.ico.
> Because non-static requests fall through to dynamic routes when no static route
matches, root-level parametric routes (such as `/:param`) or wildcard routes
(such as `/*`) will match automatic browser requests like `/favicon.ico`.
*(source: docs/Reference/Routes.md)*

**A12.2 Claim:** When unhandled, this can unexpectedly trigger route validation or application handlers.
> When
unhandled, this can trigger route validation or application handlers
unexpectedly.
*(source: docs/Reference/Routes.md)*

**A12.3 Claim:** To avoid it, register an explicit static route (such as one returning a 204 status code), or use a plugin such as fastify-no-icon.
> To prevent this, register an explicit static route (such as
returning a `204` status code), or use a plugin such as
[`fastify-no-icon`](https://github.com/jsumners/fastify-no-icon).
*(source: docs/Reference/Routes.md)*


## A13  (fastify)
**Question:** When is the request's validation error property populated, and what happens to the handler in that case?

**A13.1 Claim:** request.validationError is only set when the route has the attachValidation option enabled and validation fails; otherwise it is undefined.
> It is set only when the route has the
[`attachValidation`](./Routes.md#routes-options) option enabled and the
validation fails; otherwise it is `undefined`.
*(source: docs/Reference/Request.md)*

**A13.2 Claim:** When it is set, Fastify calls the handler instead of replying with a 400 error.
> In that case, Fastify calls the
handler instead of replying with a `400` error.
*(source: docs/Reference/Request.md)*


## A14  (aiohttp)
**Question:** Why doesn't aiohttp set a Content-Length header on multipart uploads automatically, and how can I get one?

**A14.1 Claim:** aiohttp does not set Content-Length on multipart requests because it sends multipart using chunked transfer encoding by default.
> `aiohttp` does not do that since it sends multipart
using chunked transfer encoding by default.
*(source: docs/multipart.rst)*

**A14.2 Claim:** To get a Content-Length, serialize the MultipartWriter yourself into a buffer so its size can be calculated, then send the buffer as the request body with the writer's headers.
> to serialize a :class:`MultipartWriter` by our own in the way to calculate its
size::
*(source: docs/multipart.rst)*


## A15  (django)
**Question:** What can go wrong if the real database schema and Django's migration state diverge, and which commands help verify custom operations?

**A15.1 Claim:** If the real database state and Django's view of the migration state get out of sync, the migration framework can break, potentially even leading to data loss.
> If the actual state of the database and Django's view of the state get out of
sync, this can break the migration framework, even leading to data loss.
*(source: docs/ref/migration-operations.txt)*

**A15.2 Claim:** You can use sqlmigrate and dbshell to check your database operations.
> You can use :djadmin:`sqlmigrate` and :djadmin:`dbshell` to check
your database operations.
*(source: docs/ref/migration-operations.txt)*

**A15.3 Claim:** You can use makemigrations, especially with --dry-run, to check your state operations.
> You can use :djadmin:`makemigrations`, especially
with :option:`--dry-run<makemigrations --dry-run>`, to check your state
operations.
*(source: docs/ref/migration-operations.txt)*


## A16  (rails)
**Question:** What happens in a route when the target string has no hash sign?

**A16.1 Claim:** When a string without a `#` is passed as the target, the `controller:` option is used instead of `to:`.
> You can also pass a string without a `#`, in which case the `controller:` option is used instead to `to:`.
*(source: guides/source/routing.md)*


## A17  (rails)
**Question:** How do I make the browser display a streamed file, such as an image, instead of saving it, and what is the default?

**A17.1 Claim:** To tell the browser a file is not meant to be downloaded (for example an image embedded in an HTML page), set the `:disposition` option to "inline".
> tell the browser a file is not meant to be downloaded, you can set the
`:disposition` option to "inline".
*(source: guides/source/action_controller_advanced_topics.md)*

**A17.2 Claim:** The default value of the `:disposition` option is "attachment", so the file is downloaded by default.
> The default value for this option is
"attachment".
*(source: guides/source/action_controller_advanced_topics.md)*


## A18  (tornado)
**Question:** What must be done to blocking code in a handler in order to get real concurrency?

**A18.1 Claim:** To achieve concurrency, blocking code in a handler must be replaced with non-blocking equivalents.
> to achieve concurrency blocking
code must be replaced with non-blocking equivalents
*(source: docs/faq.rst)*

**A18.2 Claim:** One option is to use a coroutine-friendly equivalent, such as tornado.gen.sleep in place of time.sleep.
> For `time.sleep`, use
   `tornado.gen.sleep` (or `asyncio.sleep`) instead
*(source: docs/faq.rst)*

**A18.3 Claim:** Another option is to adapt a callback-based equivalent into a future.
> Adapt the callback-based function into a future
*(source: docs/faq.rst)*

**A18.4 Claim:** A third option is to run the blocking code on another thread, e.g. via a ThreadPoolExecutor or IOLoop.run_in_executor.
> `concurrent.futures.ThreadPoolExecutor` can be used
   to run any blocking code on another thread
*(source: docs/faq.rst)*

**A18.5 Claim:** The simplest way to call a blocking function from a coroutine is IOLoop.run_in_executor, which returns Futures compatible with coroutines.
> The simplest way to call a blocking function from a coroutine is to
use `.IOLoop.run_in_executor`
*(source: docs/guide/coroutines.rst)*


## A19  (django)
**Question:** Why doesn't Django build a separate test database for a replica when running tests with multiple databases?

**A19.1 Claim:** A database configured with the MIRROR test setting is treated as a mirror of another database during testing, so Django does not create a separate test database for it.
> the ``replica``
database has been configured as a test mirror (using the
:setting:`MIRROR <TEST_MIRROR>` test setting), indicating that under
testing, ``replica`` should be treated as a mirror of ``default``.
*(source: docs/topics/testing/advanced.txt)*

**A19.2 Claim:** Instead of creating a test replica, Django redirects the replica connection to point at default, so writes to default appear on replica because they are the same database.
> a test version of ``replica``
will *not* be created. Instead the connection to ``replica``
will be redirected to point at ``default``.
*(source: docs/topics/testing/advanced.txt)*

**A19.3 Claim:** Independent test databases would have no replication between them, so data written to the primary would not be visible on the replica; mirroring compensates for this.
> When the test databases are created, there won't be any replication,
and as a result, data created on the primary won't be seen on the
replica.
*(source: docs/topics/testing/advanced.txt)*

**A19.4 Claim:** Because mirroring depends on transactions, tests must use TransactionTestCase rather than TestCase.
> [Autocannon](https://github.com/mcollina/autocannon): An HTTP/1.1 benchmarking
*(source: docs/Guides/Benchmarking.md)*


## A20  (aiohttp)
**Question:** Which kinds of proxy servers does the client support, and which argument do I pass to use one?

**A20.1 Claim:** The client supports plain HTTP proxies and HTTP proxies that can be upgraded to HTTPS via the HTTP CONNECT method.
> aiohttp supports plain HTTP proxies and HTTP proxies that can be
upgraded to HTTPS via the HTTP CONNECT method.
*(source: docs/client_advanced.rst)*

**A20.2 Claim:** Proxies that must be connected to via https:// have only limited support.
> aiohttp has a limited
support for proxies that must be connected to via ``https://``
*(source: docs/client_advanced.rst)*

**A20.3 Claim:** To use a proxy, pass the proxy parameter.
> To connect, use the *proxy* parameter::
*(source: docs/client_advanced.rst)*
