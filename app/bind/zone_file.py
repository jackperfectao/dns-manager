from datetime import datetime, timezone
from jinja2 import Template

ZONE_FILE_TEMPLATE = """\
$TTL {{ default_ttl }}
$ORIGIN {{ origin }}
@   IN  SOA {{ primary_ns }} {{ admin_email }} (
            {{ serial }}  ; serial
            {{ refresh }}  ; refresh
            {{ retry }}  ; retry
            {{ expire }}  ; expire
            {{ minimum_ttl }}  ; minimum TTL
        )
{% for r in ns_records %}
    IN  NS  {{ r.target }}
{% endfor %}
{% for r in a_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  A       {{ r.target }}
{% endfor %}
{% for r in aaaa_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  AAAA    {{ r.target }}
{% endfor %}
{% for r in cname_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  CNAME   {{ r.target }}
{% endfor %}
{% for r in mx_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  MX  {{ r.priority }} {{ r.target }}
{% endfor %}
{% for r in txt_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  TXT {{ r.target }}
{% endfor %}
{% for r in ns_zone_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  NS  {{ r.target }}
{% endfor %}
{% for r in srv_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  SRV {{ r.priority }} {{ r.weight }} {{ r.port }} {{ r.target }}
{% endfor %}
{% for r in ptr_records %}
{{ "@" if r.name == "@" else r.name }}   {{ r.ttl }}    IN  PTR {{ r.target }}
{% endfor %}
"""

_template = Template(ZONE_FILE_TEMPLATE)


def generate_zone_file(
    origin: str,
    soa_primary_ns: str,
    soa_admin_email: str,
    soa_serial: int,
    soa_refresh: int,
    soa_retry: int,
    soa_expire: int,
    soa_minimum_ttl: int,
    default_ttl: int,
    records: list[dict],
) -> str:
    from app.bind.record import validate_zone_name, DNS_NAME_RE

    data = {
        "default_ttl": default_ttl,
        "origin": ensure_trailing_dot(origin),
        "primary_ns": ensure_trailing_dot(soa_primary_ns),
        "admin_email": format_admin_email(soa_admin_email),
        "serial": soa_serial,
        "refresh": soa_refresh,
        "retry": soa_retry,
        "expire": soa_expire,
        "minimum_ttl": soa_minimum_ttl,
        "a_records": [],
        "aaaa_records": [],
        "cname_records": [],
        "mx_records": [],
        "txt_records": [],
        "ns_records": [],
        "ns_zone_records": [],
        "srv_records": [],
        "ptr_records": [],
    }

    for r in records:
        rd = {
            "name": r["name"],
            "ttl": r["ttl"],
            "type": r["type"].upper(),
            "target": r["target"],
            "priority": r.get("priority") or 0,
            "weight": r.get("weight") or 0,
            "port": r.get("port") or 0,
        }
        rtype = r["type"].upper()
        if rtype == "A":
            data["a_records"].append(rd)
        elif rtype == "AAAA":
            data["aaaa_records"].append(rd)
        elif rtype == "CNAME":
            data["cname_records"].append(rd)
        elif rtype == "MX":
            data["mx_records"].append(rd)
        elif rtype == "TXT":
            rd["target"] = quote_txt(r["target"])
            data["txt_records"].append(rd)
        elif rtype == "NS":
            data["ns_zone_records"].append(rd)
        elif rtype == "SRV":
            data["srv_records"].append(rd)
        elif rtype == "PTR":
            data["ptr_records"].append(rd)

    return _template.render(**data)


def next_soa_serial(current_serial: int) -> int:
    now = datetime.now(timezone.utc)
    today_base = now.year * 1000000 + now.month * 10000 + now.day * 100

    current_base = current_serial // 100
    current_seq = current_serial % 100

    if current_base == today_base // 100:
        if current_seq >= 99:
            return current_serial + 1
        return today_base + current_seq + 1

    return today_base + 1


def ensure_trailing_dot(s: str) -> str:
    if not s:
        return s
    if not s.endswith("."):
        return s + "."
    return s


def format_admin_email(email: str) -> str:
    email = email.strip()
    if "@" in email:
        parts = email.split("@", 1)
        return ensure_trailing_dot(parts[0] + "." + parts[1])
    return ensure_trailing_dot(email)


def quote_txt(s: str) -> str:
    s = s.replace('"', '\\"')
    return f'"{s}"'
