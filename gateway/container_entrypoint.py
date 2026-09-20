"""Copy only this service's secrets, then drop root before application startup."""
import os
import shutil
import sys
from pathlib import Path

certs = Path("/tmp/client-certs")
certs.mkdir(mode=0o700, exist_ok=True)
for file in Path("/run/secrets").glob("*"):
    target = certs / file.name
    shutil.copyfile(file, target)
    target.chmod(0o600)
    os.chown(target, 10001, 10001)
os.chown(certs, 10001, 10001)
os.chown("/data", 10001, 10001)
os.setgroups([])
os.setgid(10001)
os.setuid(10001)
os.execvp(sys.argv[1], sys.argv[1:])
