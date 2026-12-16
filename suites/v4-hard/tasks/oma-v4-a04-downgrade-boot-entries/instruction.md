After downgrading my kernel and letting the boot hooks finish, systemd-boot still selects the old image. The old version is still present in the modules directory for the running session, and a snapshot still needs it. Rebuilding again can import the wrong version even though the package transaction installed the downgraded one.

The rebuilt live entry and loader default should track the installed kernel. Snapshot entries must keep booting their own images. A rebuild from an image with incomplete package records should still keep the available kernels.
