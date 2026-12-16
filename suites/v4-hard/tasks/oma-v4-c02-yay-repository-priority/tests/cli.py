"""Run yay's search through libalpm with three local sync databases."""
import io
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


def database(path, names):
    with tarfile.open(path, "w:gz") as archive:
        for name in names:
            record = f"%FILENAME%\n{name}-1-1-any.pkg.tar.zst\n\n%NAME%\n{name}\n\n%VERSION%\n1-1\n\n%DESC%\nA local search fixture\n\n%ARCH%\nany\n".encode()
            header = tarfile.TarInfo(f"{name}-1-1/desc")
            header.size = len(record)
            archive.addfile(header, io.BytesIO(record))


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/"db/local").mkdir(parents=True)
    (root/"db/sync").mkdir()
    (root/"db/local/ALPM_DB_VERSION").write_text("9\n")
    for repo in ["overlay","extra","staging"]:
        database(root/f"db/sync/{repo}.db", ["paper","paperclip"])
    binary = root/"yay"
    subprocess.run(["go","build","-buildvcs=false","-o",binary,"."],check=True,timeout=90)
    for ordered in [("staging","extra","overlay"),("extra","overlay","staging")]:
        conf = root/"pacman.conf"
        conf.write_text(f"[options]\nDBPath = {root}/db\nArchitecture = auto\nSigLevel = Never\n"+
                        "".join(f"\n[{repo}]\nServer = file://{root}\n" for repo in ordered))
        env = {**os.environ,"XDG_CONFIG_HOME":str(root/"cfg"),"XDG_CACHE_HOME":str(root/"cache"),
               "LC_ALL":"C","NO_COLOR":"1"}
        for direction in ["--topdown","--bottomup"]:
            result=subprocess.run([binary,"-Ss","--repo","--config",conf,"--color","never",direction,"paper"],
                                  check=True,capture_output=True,text=True,env=env,timeout=10)
            pairs=re.findall(r"(?m)^(overlay|extra|staging)/(paper(?:clip)?)\s",result.stdout)
            expected=[(repo,name) for name in ["paper","paperclip"] for repo in ordered]
            if direction=="--bottomup": expected.reverse()
            assert pairs==expected, (ordered,direction,pairs,expected,result.stdout,result.stderr)
            print("PASS yay -Ss", direction, *ordered)
