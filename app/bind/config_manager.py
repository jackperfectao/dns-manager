import os
import pathlib
import threading
from datetime import datetime, timezone

from app.bind.rndc import RNDC
from app.bind.validator import Validator
from app.bind.named_conf import generate_named_conf, build_acl_name, build_zone_file_path
from app.bind.zone_file import generate_zone_file


class ConfigManager:
    def __init__(self, settings, database):
        self.settings = settings
        self.db = database
        self.rndc = RNDC(settings.bind9_rndc_path, settings.bind9_rndc_config, settings.bind9_rndc_server)
        self.validator = Validator(settings.bind9_named_checkconf, settings.bind9_named_checkzone)
        self._lock = threading.Lock()

    def regenerate_named_conf(self) -> None:
        with self._lock:
            views = self.db.list_views()

            acls = []
            for v in views:
                entries = self._split_acl(v["match_clients"])
                acls.append({"name": build_acl_name(v["name"]), "entries": entries})

            view_blocks = []
            for v in views:
                zones = self.db.list_zones_by_view(v["id"])
                zone_blocks = []
                for z in zones:
                    if z["type"] == "master" and z.get("file_path"):
                        zone_blocks.append(
                            {
                                "name": z["name"],
                                "type": z["type"],
                                "file_path": z["file_path"],
                                "allow_update": z["allow_update"],
                            }
                        )

                match_clients = v["match_clients"]
                entries = self._split_acl(v["match_clients"])
                if len(entries) > 1 or (len(entries) == 1 and entries[0] not in ("any", "none", "localhost")):
                    match_clients = build_acl_name(v["name"])

                view_blocks.append(
                    {
                        "name": v["name"],
                        "match_clients": match_clients,
                        "recursion": v["recursion"],
                        "allow_transfer": v["allow_transfer"],
                        "zones": zone_blocks,
                    }
                )

            data = {
                "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "directory": os.path.dirname(self.settings.bind9_config_path),
                "listen_on_v6": True,
                "global_recursion": False,
                "dnssec_validation": True,
                "enable_statistics_channel": True,
                "acls": acls,
                "views": view_blocks,
            }

            content = generate_named_conf(data)

            tmp_path = self.settings.bind9_config_path + ".tmp"
            pathlib.Path(tmp_path).write_text(content)
            os.chmod(tmp_path, 0o640)

            self.validator.check_conf(tmp_path)

            os.rename(tmp_path, self.settings.bind9_config_path)

    def regenerate_zone_file(self, zone_id: str) -> None:
        with self._lock:
            zone = self.db.get_zone(zone_id)
            if not zone or zone["type"] != "master":
                return

            view = self.db.get_view(zone["view_id"])
            if not view:
                return

            records = self.db.list_records_by_zone(zone_id)
            soa = self.db.get_soa_params(zone_id)
            if not soa:
                return

            zone_dir = os.path.join(self.settings.bind9_zone_dir, view["name"])
            os.makedirs(zone_dir, exist_ok=True)

            default_ttl = soa["minimum_ttl"] or 3600

            record_inputs = []
            for r in records:
                record_inputs.append(
                    {
                        "name": r["name"],
                        "type": r["type"],
                        "ttl": r["ttl"],
                        "target": r["target"],
                        "priority": r.get("priority"),
                        "weight": r.get("weight"),
                        "port": r.get("port"),
                    }
                )

            zone_content = generate_zone_file(
                zone["name"],
                soa["primary_ns"],
                soa["admin_email"],
                soa["serial"],
                soa["refresh"],
                soa["retry"],
                soa["expire"],
                soa["minimum_ttl"],
                default_ttl,
                record_inputs,
            )

            tmp_path = zone["file_path"] + ".tmp"
            pathlib.Path(tmp_path).write_text(zone_content)
            os.chmod(tmp_path, 0o640)

            self.validator.check_zone(zone["name"], tmp_path)

            os.rename(tmp_path, zone["file_path"])

    def apply_changes(self, scope: str, zone_id: str = "") -> None:
        if scope == "full":
            self.regenerate_named_conf()
            self.rndc.reload()
        elif scope == "zone" and zone_id:
            zone = self.db.get_zone(zone_id)
            if not zone:
                raise ValueError(f"zone not found: {zone_id}")
            view = self.db.get_view(zone["view_id"])
            if not view:
                raise ValueError(f"view not found for zone: {zone_id}")
            self.regenerate_zone_file(zone_id)
            self.rndc.reload_zone(view["name"], zone["name"])
        else:
            raise ValueError(f"invalid scope: {scope}")

    def create_initial_zone(self, zone: dict, soa_params: dict) -> None:
        view = self.db.get_view(zone["view_id"])
        if not view:
            raise ValueError(f"view not found: {zone['view_id']}")

        zone_dir = os.path.join(self.settings.bind9_zone_dir, view["name"])
        os.makedirs(zone_dir, exist_ok=True)

        zone["file_path"] = build_zone_file_path(self.settings.bind9_zone_dir, view["name"], zone["name"])

        default_ttl = soa_params.get("minimum_ttl") or 3600

        zone_content = generate_zone_file(
            zone["name"],
            soa_params["primary_ns"],
            soa_params["admin_email"],
            soa_params["serial"],
            soa_params["refresh"],
            soa_params["retry"],
            soa_params["expire"],
            soa_params["minimum_ttl"],
            default_ttl,
            [],
        )

        pathlib.Path(zone["file_path"]).write_text(zone_content)
        os.chmod(zone["file_path"], 0o640)

    def status(self) -> str:
        return self.rndc.status()

    def _split_acl(self, acl: str) -> list[str]:
        if not acl:
            return ["none"]
        entries = [p.strip() for p in acl.split(";") if p.strip()]
        return entries if entries else ["none"]
