import subprocess


class ValidationError(Exception):
    def __init__(self, tool: str, path: str, output: str):
        self.tool = tool
        self.path = path
        self.output = output
        super().__init__(f"{tool} failed for {path}: {output}")


class Validator:
    def __init__(self, check_conf_path: str, check_zone_path: str):
        self.check_conf_path = check_conf_path
        self.check_zone_path = check_zone_path

    def check_conf(self, config_path: str) -> None:
        if not self.check_conf_path:
            return
        result = subprocess.run(
            [self.check_conf_path, config_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            raise ValidationError("named-checkconf", config_path, result.stdout + "\n" + result.stderr)

    def check_zone(self, zone_name: str, zone_file_path: str) -> None:
        if not self.check_zone_path:
            return
        result = subprocess.run(
            [self.check_zone_path, zone_name, zone_file_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            raise ValidationError("named-checkzone", zone_file_path, result.stdout + "\n" + result.stderr)
