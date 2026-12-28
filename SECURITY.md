# Security boundaries

## What runs

The offline matcher reads a task from one argument or up to 4,097 characters
on standard input. The accepted limit is 4,096 characters. It prints a
decision without echoing the task. Arguments may still be visible to shell
history and process monitors. Use synthetic inputs or a sanitized summary.
Use Python isolated mode as shown in the [quickstart](README.md).

With an explicit root, the helper checks directory metadata and a single
named marker. It cannot establish the skill's provenance, safety, enabled
status or performance. Mapped names are local folder names. They never
become shell commands. No provider, installer, hook or other skill is
invoked by a recommendation. The host can have its own telemetry and
policies.

## What changes

The installer reads three fixed sources. It copies the skill instructions,
the Python helper and the MIT notice only under `<root>/skill-compass`.
It refuses changed files, extras, missing pieces, hardlinked files, symlinks
and Windows reparse points. Uninstall requires `--remove --apply` and an
exact match. It leaves the containing directory in place.

Use a trusted, ordinary local directory you control. Keep other writers out
during installation or removal. Path checks do not defend against a
concurrent attacker replacing files or mount points. Avoid network shares,
synchronized folders and elevated privileges. A power interruption can
leave a partial directory. Inspect and preserve any work before moving an
incomplete copy aside. There is no automatic update or recursive cleanup.

## Reporting a concern

If GitHub offers private vulnerability reporting here, use the Security
tab. Otherwise open a minimal issue asking the maintainer for a private
channel. Keep secrets, customer tasks and exploitation details out of public
issues. Include the commit ID, interpreter version and a sanitized description
of the unexpected effect in the private report.
