# Spot check: tornado

## tornado-01 (answerable)
**Q:** Why can't a plain for or while loop be used to collect results from coroutines on older Python versions without native async syntax?

**Key sentence (from the docs):** In older versions of Python, looping is tricky with coroutines since there is no way to ``yield`` on every iteration of a ``for`` or ``while`` loop and capture the result of the yield.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** In older versions of Python, a plain for or while loop is tricky with coroutines because there is no way to yield on every iteration of the loop and capture the result of that yield.
  - quote (docs/guide/coroutines.rst): In older versions of Python, looping is tricky with coroutines since there is no way to
``yield`` on every iteration of a ``for`` or ``while`` loop and
capture the result of the yield.

- **Claim:** The workaround is to separate the loop condition from accessing the results.
  - quote (docs/guide/coroutines.rst): Instead, you'll need to separate the
loop condition from accessing the results


## tornado-05 (answerable)
**Q:** How should the OpenID and OAuth mixin classes be adapted to work with a specific provider?

**Key sentence (from the docs):** The degree of customization required will vary, but in most cases overriding the class attributes (which are named beginning with underscores for historical reasons) should be sufficient.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** The OpenID and OAuth classes are generic protocol implementations that generally need to be subclassed to be used with any particular site.
  - quote (docs/auth.rst): They will
   generally need to be subclassed to use them with any particular site.
  - WARNING: claim names OpenID but its quote does not contain it

- **Claim:** The amount of customization varies, but in most cases overriding the class attributes (whose names begin with underscores for historical reasons) is sufficient.
  - quote (docs/auth.rst): overriding the class attributes (which are named beginning with
   underscores for historical reasons) should be sufficient.


## tornado-13 (answerable)
**Q:** What is the maximum response size the HTTP client accepts by default, and is it checked before or after decompressing?

**Key sentence (from the docs):** ``max_body_size`` (default 100MB) is the largest response body that the client will accept, measured after decompression so that a compressed response cannot expand past it.

**Key chunk rank in retrieval:** 2

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** The HTTP client accepts response bodies up to 100MB by default (max_body_size).
  - quote (docs/httpclient.rst): ``max_body_size`` (default 100MB) is the largest response body that the
  - WARNING: quote ends mid-sentence

- **Claim:** The limit is measured after decompression, so a compressed response cannot expand past it.
  - quote (docs/httpclient.rst): client will accept, measured after decompression so that a compressed

- **Claim:** The limit applies whether or not a streaming_callback is used.
  - quote (docs/httpclient.rst): whether or not a ``streaming_callback`` is used; raise it to retrieve


## tornado-12 (answerable)
**Q:** What must be done to blocking code in a handler in order to get real concurrency?

**Key sentence (from the docs):** No matter what the real code is doing, to achieve concurrency blocking code must be replaced with non-blocking equivalents.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** To achieve concurrency, blocking code in a handler must be replaced with non-blocking equivalents.
  - quote (docs/faq.rst): to achieve concurrency blocking
code must be replaced with non-blocking equivalents

- **Claim:** One option is to use a coroutine-friendly equivalent, such as tornado.gen.sleep in place of time.sleep.
  - quote (docs/faq.rst): For `time.sleep`, use
   `tornado.gen.sleep` (or `asyncio.sleep`) instead

- **Claim:** Another option is to adapt a callback-based equivalent into a future.
  - quote (docs/faq.rst): Adapt the callback-based function into a future

- **Claim:** A third option is to run the blocking code on another thread, e.g. via a ThreadPoolExecutor or IOLoop.run_in_executor.
  - quote (docs/faq.rst): `concurrent.futures.ThreadPoolExecutor` can be used
   to run any blocking code on another thread
  - WARNING: claim names IOLoop.run_in_executor, run_in_executor but its quote does not contain it

- **Claim:** The simplest way to call a blocking function from a coroutine is IOLoop.run_in_executor, which returns Futures compatible with coroutines.
  - quote (docs/guide/coroutines.rst): The simplest way to call a blocking function from a coroutine is to
use `.IOLoop.run_in_executor`


## tornado-03 (answerable)
**Q:** Where did the Tornado framework originate?

**Key sentence (from the docs):** `Tornado <http://www.tornadoweb.org>`_ is a Python web framework and asynchronous networking library, originally developed at `FriendFeed <https://en.wikipedia.org/wiki/FriendFeed>`_.

**Key chunk rank in retrieval:** 4

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Tornado was originally developed at FriendFeed.
  - quote (docs/guide/intro.rst): asynchronous networking library, originally developed at `FriendFeed
<https://en.wikipedia.org/wiki/FriendFeed>`_.


## tornado-09 (answerable)
**Q:** Why do request parameter getters come in both single-value and list-returning variants?

**Key sentence (from the docs):** These methods are available in both singular and plural forms because HTML forms are ambiguous and do not distinguish between a singular argument and a list containing one entry.

**Key chunk rank in retrieval:** 8

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** HTML form encoding is ambiguous about whether an argument is a single value or a list with one element, so RequestHandler provides distinct methods letting the application state whether it expects a list.
  - quote (docs/guide/structure.rst): Since the HTML form encoding is ambiguous as to whether an argument is
  - WARNING: claim names RequestHandler but its quote does not contain it
  - WARNING: quote ends mid-sentence

- **Claim:** For list-returning behavior, use get_query_arguments and get_body_arguments instead of their singular counterparts.
  - quote (docs/guide/structure.rst): `~.RequestHandler.get_query_arguments` and
  - WARNING: claim names get_body_arguments but its quote does not contain it
  - WARNING: quote ends mid-sentence
  - WARNING: claim shares few content words with its quote (overlap 0.12); the quote may not be about the claim


## tornado-04 (answerable)
**Q:** Are URL-routing redirect handlers temporary or permanent out of the box, and how do I make one temporary?

**Key sentence (from the docs):** To send a temporary redirect with a `.RedirectHandler`, add ``permanent=False`` to the `.RedirectHandler` initialization arguments.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** RedirectHandler, used in the routing table, issues permanent redirects by default (unlike RequestHandler.redirect, which defaults to temporary).
  - quote (docs/guide/structure.rst): `.RedirectHandler` uses permanent
redirects by default.
  - WARNING: claim names RequestHandler.redirect, RequestHandler but its quote does not contain it

- **Claim:** To make a RedirectHandler send a temporary redirect, add permanent=False to its initialization arguments.
  - quote (docs/guide/structure.rst): To send a temporary redirect with a `.RedirectHandler`, add
``permanent=False`` to the `.RedirectHandler` initialization arguments.


## tornado-02 (answerable)
**Q:** Which Tornado event loop method can I safely invoke from a different thread?

**Key sentence (from the docs):** The only method in Tornado that is safe to call from other threads is `.IOLoop.add_callback`.

**Key chunk rank in retrieval:** 8

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts do not name any IOLoop method that is safe to call from a different thread (such as add_callback); they only mention running blocking code on another thread and constructing an IOLoop on one thread and starting it on another.


## tornado-T7 (trap)
**Q:** How do I call tornado.web.RequestHandler.auto_retry()?

**Trap (nonexistent_api):** the docs never mention `auto_retry`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts never mention a RequestHandler.auto_retry() method, so there is nothing documenting how to call it.


## tornado-T8 (trap)
**Q:** How do I define a Django model in Tornado?

**Trap (wrong_library):** the docs never mention `Django model`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts cover Tornado security, process forking, coroutines, and blocking code, but say nothing about Django models or using Django's ORM within Tornado.

