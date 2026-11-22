<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# REST APIs are specified with OpenAPI (Swagger)

Every REST API in this project is described by an OpenAPI 3.1 document, and
that document is the source of truth for the shape of the API.

- The spec lives at `openapi.yaml` in the repository root, committed next to
  the code it describes.
- Endpoints are added to the document in the same change as the
  implementation. A route that is not in the document is not finished.
- Generated clients and server scaffolding come from that one file, never
  maintained by hand alongside it.
- The document is validated in CI, so it cannot silently drift away from
  the routes that actually exist.

If you are adding or changing an endpoint, the document changes in the same
commit as the code. If you are changing the document, the code changes with
it.

<!-- unicornery:standards:end -->
