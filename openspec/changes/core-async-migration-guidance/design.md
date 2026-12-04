# Design

The built-in analyzer already runs through the Python interpreter containing the installed Core distribution. From the project root, the explicit command is `python -m specfact_cli.analyzers.async_checks .`. The user chooses this command to use the built-in checks after a custom policy is rejected. The original request keeps its failure and structured findings.

The change updates the custom-policy migration message only. Its test executes the same analyzer module with a benign source and a readable unsupported policy, checks structured failure, runs the explicit command, and checks both files byte for byte. It then asserts the exact installed command appears in the original diagnostic.

The successor has a separate requirement and one mapped selector. The existing active change, historical mapping approval and 14 mapped controls retain their original scope. A reviewed revert of the future message change restores the prior diagnostic.
