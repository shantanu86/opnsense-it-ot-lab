# Security boundaries

This repository targets one disposable VirtualBox lab with static addresses. Check out the code in a new directory separate from private automation files. Inspect every script before running it. Do not attach real industrial equipment or run the tests on an enterprise network.

* Keep API downloads, PKI material, configuration exports, snapshots, receipts and raw logs outside public repositories. The ignore file is a fallback. It cannot remove previously committed data.
* Use a dedicated API identity and only the privileges needed for the current phase. Protect the Windows account and restrict local file permissions. Revoke the API key after the exercise if it is no longer needed.
* If credentials are exposed, revoke them immediately, replace them, inspect API activity and remove the material from repository history. Deleting a file in a later commit leaves previous versions accessible.
* The workflow uses simulated data only. Do not configure production secrets or a runner with access to the firewall.
* The script timer relies on an active terminal, network and API. Keep console access and backups. Never use the timer as the sole recovery mechanism.

For sensitive findings use a private reporting channel. Public issues should include only sanitized reproduction steps.
