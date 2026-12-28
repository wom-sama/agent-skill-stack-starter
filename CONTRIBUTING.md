# Contributing

One useful contribution is a short task the helper currently misunderstands.
Use an invented example in English or Vietnamese. Leave out client material,
local account names and credentials.

1. State the intended decision and the evidence a person could check.
2. Add a failing example and a nearby case that must keep working.
3. Make the smallest useful change. Keep the offline path dependency-free.
4. Run `python -I -B -X utf8 -m unittest discover -s tests -v`. Include the
   OS, Python version, results and skipped cases in your pull request.

Submit only work you may share under the [MIT license](LICENSE). Keep
third-party skill bundles, datasets and binaries out of the repository.
Use the [security guidance](SECURITY.md) for sensitive findings.
