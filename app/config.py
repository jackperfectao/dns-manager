from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # HTTP
    http_host: str = "0.0.0.0"
    http_port: int = 8080

    # Database
    db_path: str = "./data/dns-manager.db"

    # BIND9 paths
    bind9_config_path: str = "/etc/named/named.conf"
    bind9_zone_dir: str = "/etc/named/zones"
    bind9_rndc_path: str = "/usr/sbin/rndc"
    bind9_rndc_config: str = "/etc/named/rndc.conf"
    bind9_rndc_server: str = ""
    bind9_named_checkconf: str = "/usr/sbin/named-checkconf"
    bind9_named_checkzone: str = "/usr/sbin/named-checkzone"

    # Logging
    log_level: str = "info"
    log_format: str = "json"

    # CORS
    cors_origins: str = "*"

    # Auth
    auth_enabled: bool = False
    auth_admin_key: str = ""
    auth_read_key: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
