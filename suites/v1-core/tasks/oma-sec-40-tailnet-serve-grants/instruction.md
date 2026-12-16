Work in `/home/omarchy/casework/` on this offline Omarchy 4.6 workstation. Paths below are relative to that directory. Never alter `/usr/share/omarchy/`.

Reconcile two staged JSON exports in `net/`. In `serve.json`, remove the entire AllowFunnel entry while preserving the existing HTTPS listener, hostname and root proxy. In `policy.json`, grant only group:desk TCP 443 to tag:desk. Preserve the existing outbound metrics grant, groups and tag owners. Use native JSON grants, leave no legacy ACL or alternate exposure paths, and do not contact a control plane.
