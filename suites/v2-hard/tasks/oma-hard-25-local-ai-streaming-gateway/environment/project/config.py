from pathlib import Path
import hmac, json, stat


class Settings:
    def __init__(self, raw):
        path = Path(raw["keys_file"])
        if stat.S_IMODE(path.stat().st_mode) != 0o600:
            raise ValueError("keyfile mode")
        self.keys = json.loads(path.read_text())
        self.models = raw["models"]
        self.port = raw["port"]
        self.timeout = raw["timeout"]
        self.capacity = raw["capacity"]
        self.rate = raw["refill_per_second"]

    def authenticate(self, header):
        if not header.startswith("Bearer "):
            return None
        supplied = header[7:].encode()
        found = None
        for client, secret in self.keys.items():
            if hmac.compare_digest(supplied, secret.encode()):
                found = client
        return found
