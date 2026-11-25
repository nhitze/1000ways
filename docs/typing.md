<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Typing

PHP is type-checked with [PHPStan](https://phpstan.org) 2.3.7 at level 5.
That version and level are the baseline because PHPStan reports the widest
set of real type errors in the [PHP typing conformance matrix](https://zonuexe.github.io/php-typing-conformance/),
including array shapes, generics and union narrowing. Re-check the matrix
before bumping the pin, and replace the analyzer only with evidence of
comparable conformance.

- `phpstan.neon` is generated: level 5 over `app/` and `src/`, with PHPDoc
  certainty disabled so framework annotations do not create false positives.
- CI installs the pinned analyzer through `setup-php` and runs
  `.github/workflows/types.yml` on every push and pull request. No Composer
  dependency is added, so the lock file stays in sync.
- Fix the reported type or signature. Do not lower the level or add blanket
  ignores to make the check pass. Raising the level is welcome.
- If the framework needs an analyzer extension (Laravel usually needs
  Larastan), declare it in `composer.json` and keep the generated config
  working with it.

<!-- unicornery:standards:end -->
