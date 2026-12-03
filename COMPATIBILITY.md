# STAR Compatibility Policy

STAR uses semantic versioning for the installed interpreter and documents the language version in each release.

- Patch releases fix implementation defects without intentionally changing valid program behavior.
- Minor releases may add syntax, standard-library modules, diagnostics, and CLI commands. Existing valid programs retain their established behavior; new keywords are introduced carefully and documented.
- Major releases may change existing syntax or semantics only with a migration guide and explicit release notes.
- Runtime errors and static-analysis warnings may become more precise without being treated as language changes.
- Standard-library APIs are versioned with the language. Existing names and argument behavior are retained for the duration of a major release.
- Experimental host integration is opt-in and separate from the core language.

The v1.0 compatibility baseline is defined by [LANGUAGE_SPEC.md](LANGUAGE_SPEC.md), [CLI_REFERENCE.md](CLI_REFERENCE.md), and the executable regression suite. Python is an implementation detail; STAR source is not Python source.
