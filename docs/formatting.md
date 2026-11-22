<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Formatting and linting

PHP is formatted with `pint`; run it before committing:

```sh
vendor/bin/pint
```

Frontend is formatted by whatever the preset's stack provides. Run that
project's own formatter rather than a global one, so a generated project can
never disagree with its own tooling.

<!-- unicornery:standards:end -->
