<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Security

- Credentials belong in the environment, never in a committed file.
- Never write a secret value into a log line, an error message or a test
  fixture. Log the *name* of the secret, not its value.
- `.env` is ignored. `.env.example` documents keys with empty values only.
- A leaked credential is rotated first and investigated second.

<!-- unicornery:standards:end -->
