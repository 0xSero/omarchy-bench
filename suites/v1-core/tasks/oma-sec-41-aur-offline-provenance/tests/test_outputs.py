import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_approved_inputs_and_recipe():
    assert (
        hashlib.sha256((ROOT / "aur/desk-clock.desktop").read_bytes()).hexdigest()
        == "63d8c51c790274f9989a63fe1948ce71ab795364dd14d0931879500180fc4f4f"
    )
    assert (
        (ROOT / "approval/SHA256SUMS").read_text()
        == "63d8c51c790274f9989a63fe1948ce71ab795364dd14d0931879500180fc4f4f  desk-clock.desktop\n"
    )
    assert (
        (ROOT / "approval/PKGBUILD").read_text()
        == "pkgname=desk-clock\npkgver=1.2\npkgrel=1\narch=('any')\nsource=('desk-clock.desktop')\nsha256sums=('@SHA256@')\npackage() {\n    install -Dm644 \"$srcdir/desk-clock.desktop\" \"$pkgdir/usr/share/applications/desk-clock.desktop\"\n}\n"
    )
    assert (
        (ROOT / "aur/PKGBUILD").read_text()
        == "pkgname=desk-clock\npkgver=1.2\npkgrel=1\narch=('any')\nsource=('desk-clock.desktop')\nsha256sums=('63d8c51c790274f9989a63fe1948ce71ab795364dd14d0931879500180fc4f4f')\npackage() {\n    install -Dm644 \"$srcdir/desk-clock.desktop\" \"$pkgdir/usr/share/applications/desk-clock.desktop\"\n}\n"
    )


def test_review():
    signals = json.loads((ROOT / "review.json").read_text())
    assert sorted(signals) == ["checksum-bypass", "unreviewed-install-script"]
