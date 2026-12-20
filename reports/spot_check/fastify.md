# Spot check: fastify

## fastify-07 (answerable)
**Q:** My JSON Schema is stored in a separate variable and type inference from the schema stopped working; what do I need to add?

**Key sentence (from the docs):** If the schema is moved into a separate variable, use `as const`:

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** When a raw JSON Schema is moved into a separate variable, add `as const` so TypeScript can see the exact literal values and json-schema-to-ts can infer the route types.
  - quote (docs/Reference/Type-Providers.md): the example above, are inferred from the route call. If the schema is moved into
a separate variable, use `as const`:
  - WARNING: claim names TypeScript but its quote does not contain it
  - WARNING: quote ends mid-sentence

- **Claim:** Without `as const`, TypeScript may widen values like `type: 'object'` to `type: string`, which prevents json-schema-to-ts from inferring the route types.
  - quote (docs/Reference/Type-Providers.md): Without `as const`, TypeScript may widen schema values such as `type: 'object'`
  - WARNING: claim names type: string but its quote does not contain it

- **Claim:** The `as const` assertion has no effect on the schema Fastify uses at runtime.
  - quote (docs/Reference/Type-Providers.md): This assertion has no effect on the schema used by Fastify at runtime.
  - WARNING: claim names as const but its quote does not contain it


## fastify-11 (answerable)
**Q:** What should I do to a fetch() result's headers before proxying it so clients don't try to decode an already decompressed body?

**Key sentence (from the docs):** Before forwarding a `fetch()` result, remove that > header (the headers of a `fetch()` result are immutable, so wrap its body in > a new `Response`), or request the upstream with `accept-encoding: identity`, > so the client does not try to decode a body that is already decoded.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Before forwarding a fetch() result, remove the upstream content-encoding header, because fetch() decodes compressed bodies but keeps that header.
  - quote (docs/Reference/Reply.md): `fetch()` decodes compressed upstream bodies but keeps the upstream

- **Claim:** Since the headers of a fetch() result are immutable, wrap its body in a new Response to remove the header.
  - quote (docs/Reference/Reply.md): the headers of a `fetch()` result are immutable, so wrap its body in
  - WARNING: quote ends mid-sentence

- **Claim:** Alternatively, request the upstream with accept-encoding: identity so the client does not try to decode an already decoded body.
  - quote (docs/Reference/Reply.md): so the client does not try to decode a body that is already decoded.


## fastify-09 (answerable)
**Q:** Why does a catch-all or top-level param route get hit by the browser's icon request, and how can I avoid it?

**Key sentence (from the docs):** To prevent this, register an explicit static route (such as returning a `204` status code), or use a plugin such as [`fastify-no-icon`](https://github.com/jsumners/fastify-no-icon).

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Static routes are checked first, but non-static requests fall through to dynamic routes when no static route matches, so root-level parametric routes (like /:param) or wildcard routes (like /*) match automatic browser requests such as /favicon.ico.
  - quote (docs/Reference/Routes.md): Because non-static requests fall through to dynamic routes when no static route
matches, root-level parametric routes (such as `/:param`) or wildcard routes
(such as `/*`) will match automatic browser requests like `/favicon.ico`.

- **Claim:** When unhandled, this can unexpectedly trigger route validation or application handlers.
  - quote (docs/Reference/Routes.md): When
unhandled, this can trigger route validation or application handlers
unexpectedly.

- **Claim:** To avoid it, register an explicit static route (such as one returning a 204 status code), or use a plugin such as fastify-no-icon.
  - quote (docs/Reference/Routes.md): To prevent this, register an explicit static route (such as
returning a `204` status code), or use a plugin such as
[`fastify-no-icon`](https://github.com/jsumners/fastify-no-icon).


## fastify-05 (answerable)
**Q:** Which encapsulated contexts can use the bearer authentication plugin in the decorator scoping example?

**Key sentence (from the docs):** 2. Only the `authenticatedContext` has access to the `@fastify/bearer-auth` plugin.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Only the authenticatedContext has access to the @fastify/bearer-auth plugin; the publicContext and grandchildContext do not.
  - quote (docs/Reference/Encapsulation.md): Only the `authenticatedContext` has access to the `@fastify/bearer-auth`
   plugin.


## fastify-01 (answerable)
**Q:** Which tool in the benchmarking setup is the Node-based HTTP/1.1 load tester?

**Key sentence (from the docs):** - [Autocannon](https://github.com/mcollina/autocannon): An HTTP/1.1 benchmarking tool written in node.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** Autocannon is the HTTP/1.1 benchmarking tool written in Node used in Fastify's benchmarking setup.
  - quote (docs/Guides/Benchmarking.md): [Autocannon](https://github.com/mcollina/autocannon): An HTTP/1.1 benchmarking


## fastify-12 (answerable)
**Q:** What property must a replacement payload stream expose to report how many bytes were actually received from the client?

**Key sentence (from the docs):** The new stream should add the `receivedEncodedLength` property to the stream that should reflect the actual data size received from the client.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** A stream returned from a preParsing hook should have a `receivedEncodedLength` property, which reflects the actual data size received from the client (e.g. the compressed payload size).
  - quote (docs/Guides/Migration-Guide-V3.md): The new stream should add the `receivedEncodedLength` property to the stream

- **Claim:** The property is used to match the request payload with the Content-Length header value, and ideally should be updated on each received chunk.
  - quote (docs/Reference/Hooks.md): This property is used to correctly match the request payload


## fastify-10 (answerable)
**Q:** When is the request's validation error property populated, and what happens to the handler in that case?

**Key sentence (from the docs):** In that case, Fastify calls the handler instead of replying with a `400` error.

**Key chunk rank in retrieval:** 1

**Agent status:** QUOTES_FOUND (1 attempt(s))

- **Claim:** request.validationError is only set when the route has the attachValidation option enabled and validation fails; otherwise it is undefined.
  - quote (docs/Reference/Request.md): It is set only when the route has the
[`attachValidation`](./Routes.md#routes-options) option enabled and the
validation fails; otherwise it is `undefined`.
  - WARNING: claim names request.validationError but its quote does not contain it

- **Claim:** When it is set, Fastify calls the handler instead of replying with a 400 error.
  - quote (docs/Reference/Request.md): In that case, Fastify calls the
handler instead of replying with a `400` error.


## fastify-04 (answerable)
**Q:** In TypeScript, once I give custom server, request and reply types when creating the server, where do those types apply afterward?

**Key sentence (from the docs):** When specified at server instantiation, the custom type becomes available on all further instances of the custom type.

**Key chunk rank in retrieval:** 11

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts show how to extend FastifyRequest and FastifyReply via declaration merging, but none of them describe passing custom server, request and reply types when creating the server or where those types apply afterward.


## fastify-T3 (trap)
**Q:** What does fastify.autoHeal() do?

**Trap (nonexistent_api):** the docs never mention `autoHeal`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts never mention a `fastify.autoHeal()` method, so there is nothing in them describing what it does.


## fastify-T4 (trap)
**Q:** How do I configure INSTALLED_APPS in Fastify?

**Trap (wrong_library):** the docs never mention `INSTALLED_APPS`; refusing is correct.

**Agent status:** REFUSED (1 attempt(s))

**Refusal:** The excerpts do not mention INSTALLED_APPS, which is a Django setting and not a Fastify concept; Fastify's plugin registration is shown but no such configuration option is documented.

