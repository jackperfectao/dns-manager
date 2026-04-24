import subprocess
import threading


class RNDC:
    def __init__(self, binary: str, config_path: str, server: str = ""):
        self.binary = binary
        self.config_path = config_path
        self.server = server
        self._lock = threading.Lock()

    def _exec(self, *args: str) -> str:
        if not self.binary:
            return ""
        cmd_args = []
        if self.config_path:
            cmd_args.extend(["-c", self.config_path])
        if self.server:
            cmd_args.extend(["-s", self.server])
        cmd_args.extend(args)

        result = subprocess.run(
            [self.binary, *cmd_args],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            output = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(f"rndc {' '.join(args)} failed: {output}")
        return result.stdout.strip() or result.stderr.strip()

    def reload(self) -> None:
        with self._lock:
            self._exec("reload")

    def reload_zone(self, view: str, zone: str) -> None:
        with self._lock:
            self._exec("reload", zone, "IN", view)

    def add_zone(self, zone: str, view: str, config: str) -> None:
        with self._lock:
            args = ["addzone", zone]
            if view:
                args.extend(["in", view])
            args.extend(["{", config, "}"])
            self._exec(*args)

    def del_zone(self, zone: str, view: str) -> None:
        with self._lock:
            args = ["delzone", zone]
            if view:
                args.extend(["in", view])
            self._exec(*args)

    def mod_zone(self, zone: str, view: str, config: str) -> None:
        with self._lock:
            args = ["modzone", zone]
            if view:
                args.extend(["in", view])
            args.extend(["{", config, "}"])
            self._exec(*args)

    def status(self) -> str:
        with self._lock:
            return self._exec("status")

    def freeze(self, zone: str, view: str) -> None:
        with self._lock:
            args = ["freeze", zone]
            if view:
                args.extend(["in", view])
            self._exec(*args)

    def thaw(self, zone: str, view: str) -> None:
        with self._lock:
            args = ["thaw", zone]
            if view:
                args.extend(["in", view])
            self._exec(*args)

    def flush_cache(self) -> None:
        with self._lock:
            self._exec("flush")

    def query_cache(self, name: str, qtype: str = "") -> str:
        with self._lock:
            args = ["lookup", name]
            if qtype:
                args.extend(["-t", qtype])
            return self._exec(*args)
