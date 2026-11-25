<!-- unicornery:standards:start -->
<!-- Generated from this project's resolved standards. Edits inside this block are overwritten by `php artisan standards:reapply`. -->

# Proof of work

"Done" is a claim, not proof. Every handoff names the measurement that
would convince a reviewer and links to the artifact that records it.

- The artifact answers four questions: what was claimed, what was measured,
  which command produced the number, and did the number meet the threshold.
  `docs/proof.md` and `proof/TEMPLATE.md` are generated into every project.
- Where the hatchery can reach the project directory, record the proof with
  `php artisan proof:record <project-slug> --title=... --metric=... --operator=gte --threshold=... --actual=...`.
  The command writes `proof/<claim>-<timestamp>-<id>.md`, records the verdict
  in Unicornery and exits non-zero when the measurement fails. A failed proof
  is still recorded: hiding it is worse than showing it.
- Where the recorder is unavailable, copy `proof/TEMPLATE.md` to
  `proof/<claim-slug>.md` and fill it in. Commit the artifact with the change
  it proves; an uncommitted proof is easy to lose and impossible to review.
- Measurements beat adjectives: "242 tests passed" is proof, "tests look good"
  is not. Put the command and the number in the artifact, never a screenshot
  of a green checkmark. Never place credentials in the command or the notes.
- Visual screenshot diffs are deferred until a browser dependency is approved.
  Text and measurements are the proof standard for now.

<!-- unicornery:standards:end -->
