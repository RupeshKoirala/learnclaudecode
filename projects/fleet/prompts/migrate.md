TODO: write the headless prompt for one module (Mission 2).

fanout.py replaces {module} with the module name, for example slug.

A good prompt for an unattended run says:
- exactly which files may change, and that nothing else may
- what "done" means, as a command the agent can run to check itself
- what must not change (behaviour, including the legacy quirks)
- what to print as the final answer, so a script can read it
