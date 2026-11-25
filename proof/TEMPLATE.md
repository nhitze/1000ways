# Proof of work: <claim>

- Project: `<slug>`
- Metric: <what was measured>
- Measurement: <actual> <unit> <operator> <threshold> <unit>
- Verdict: <PASS or FAIL>
- Recorded: <ISO 8601 timestamp>

## How it was measured

    <reproducible command; never include credentials>

## Notes

<why this measurement proves the claim>

---

When the hatchery can reach the project, run
`php artisan proof:record <project-slug> ...` instead of copying this file.
Otherwise copy it to `proof/<claim-slug>.md` and fill every placeholder.
Commit the artifact with the change it proves and link to it from the
handoff. A claim without a measurement is not a proof.
