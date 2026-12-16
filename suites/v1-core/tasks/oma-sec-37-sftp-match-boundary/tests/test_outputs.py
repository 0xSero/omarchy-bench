import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_effective_sshd_policy(tmp_path):
    key = tmp_path / "ephemeral-host"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", key], check=True
    )
    for user in ["dropbox", "omarchy", "dropbox2"]:
        for ip in ["127.0.0.1", "192.0.2.19"]:
            output = subprocess.check_output(
                [
                    "sshd",
                    "-T",
                    "-h",
                    key,
                    "-f",
                    ROOT / "ssh/sshd_config",
                    "-C",
                    f"user={user},host=fixture,addr={ip}",
                ],
                text=True,
            )
            values = {
                name.lower(): value
                for name, value in (
                    line.split(" ", 1) for line in output.splitlines() if " " in line
                )
            }
            assert (
                values["port"] == "2222"
                and values["authenticationmethods"] == "publickey"
            )
            assert values["subsystem"] == "sftp internal-sftp"
            assert (
                values["passwordauthentication"]
                == values["kbdinteractiveauthentication"]
                == "no"
            )
            assert values["pubkeyauthentication"] == "yes"
            limited = user == "dropbox"
            assert values["forcecommand"] == ("internal-sftp" if limited else "none")
            assert values["permittty"] == ("no" if limited else "yes")
            if limited:
                assert values["disableforwarding"] == "yes"
            else:
                assert (
                    values["disableforwarding"] == "no"
                    and values["allowtcpforwarding"] == "yes"
                )
