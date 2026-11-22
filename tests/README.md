<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Testing

Tests are deterministic and flat:

- No branching inside a test. If you need to branch, you need two tests.
- Mock the dependencies, never the unit under test.
- Pin time and randomness whenever output depends on them.
- One behaviour per test, named for the behaviour rather than the method.

A test that can fail for reasons unrelated to what it asserts is worse than no
test, because it trains people to ignore red.

<!-- unicornery:standards:end -->
