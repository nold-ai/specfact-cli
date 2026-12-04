## Purpose

Give external projects a runnable recovery command when Core rejects an unsupported custom async policy.

## ADDED Requirements

### Requirement: Installed async migration diagnostic

For a readable unsupported legacy custom async policy, the installed Core async checker SHALL report the supported explicit built-in command from the project root using the Python interpreter where Core is installed, without adding the project directory or PYTHONPATH to the analyzer import path. The invalid policy request SHALL fail closed with exit status 2 and preserve structured diagnostic and finding output. The checker SHALL leave the project's source and custom policy unchanged.

#### Scenario: An unsupported custom policy identifies the installed command

- **GIVEN** an external project with Python source and a readable unsupported custom legacy async policy
- **WHEN** the installed checker is asked to use the custom policy
- **THEN** it returns exit status 2 with JSON findings and a diagnostic that names the absolute path of Core’s current Python executable, safely quoted for a POSIX shell or Windows PowerShell, followed by `-E -P -m specfact_cli.analyzers.async_checks .`
- **AND** the user can run that command from the project root while the named interpreter remains available and retain the applicable findings
- **AND** both the source and custom policy stay unchanged
- **AND** if the interpreter path is unavailable, the diagnostic directs the user to a persistent Core installation without guessing a command
