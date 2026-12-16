# Offline plugin bundles

Run `./sandboxctl MANIFEST PLUGIN CATALOG OUTPUT [OVERLAY ...]` as the session owner. CATALOG is the trusted local asset store. OUTPUT is a new directory at its final location. Failed compilation must leave it absent.

Manifest and overlay files are JSON objects with a `plugins` map. Each entry has `assets` (relative regular-file names) and `loopback_tcp` (integer destination ports). A plugin's `main.sh` always launches with Bash. Each overlay may restrict the named plugin's current capabilities. An absent entry leaves that plugin's permissions alone. No overlay can grant files or ports beyond the original declaration. Symbolic links are ineligible, including in intermediate directories.

A bundle contains `plugin.service` for the user manager, `policy.nft` for the plugin's private network namespace, and the executable `run-plugin` with its exact Linux argv in `argv.json`. The user unit launches the wrapper. The namespace owner handles firewall installation separately. The firewall has a default-drop output hook and permits only approved TCP destination ports on loopback. A bundle never requires external networking.

The executing plugin sees read-only system programs and read-only admitted files under `/plugin`, its working directory. Scratch storage and HOME use a private writable `/tmp`. The inherited desktop environment is cleared. Bundles must continue to work if an original asset is renamed or replaced after compilation.
