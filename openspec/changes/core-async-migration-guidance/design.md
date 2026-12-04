# Design

The built-in analyzer already runs through the Python interpreter containing the installed Core distribution. From the project root, the explicit command is `python -E -P -m specfact_cli.analyzers.async_checks .`. The interpreter avoids the project directory and PYTHONPATH during import resolution while retaining the installed distribution, including user-site installs. The user chooses this command to use the built-in checks after a custom policy is rejected. The original request keeps its failure and structured findings.

The change updates the custom-policy migration message only. Its focused test invokes the analyzer from a controlled source environment with a benign source and a readable unsupported policy, checks structured failure, reruns the analyzer without the custom policy, and checks both files byte for byte. It then asserts the exact installed command appears in the original diagnostic. Separate installed-wheel verification runs the emitted command and checks installed import provenance.

The successor has a separate requirement and one mapped selector. The existing active change, historical mapping approval and 14 mapped controls retain their original scope. A reviewed revert of the future message change restores the prior diagnostic.
