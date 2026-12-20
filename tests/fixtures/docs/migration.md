# Migration (fixture, written for tests)

The `dict()` method was renamed.  Use `model_dump()` instead of the old name.

Calling the old name emits a DeprecationWarning at runtime.
