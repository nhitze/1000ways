<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Linting

Formatting is a check, not a suggestion. CI runs the project's formatter in
test mode and fails the build when a file would change.

Run the same check locally before pushing:

```sh
vendor/bin/pint --test
```

A lint failure is fixed by running the formatter, not by widening the rule.

<!-- unicornery:standards:end -->
