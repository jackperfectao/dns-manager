import re
import ipaddress


VALID_RECORD_TYPES = {"A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "PTR", "SOA"}
DNS_NAME_RE = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?)*\.?$")


def validate_record_type(rtype: str) -> None:
    if rtype.upper() not in VALID_RECORD_TYPES:
        raise ValueError(f"unsupported record type: {rtype}")


def validate_record(rtype: str, target: str) -> None:
    rtype = rtype.upper()
    if rtype == "A":
        _validate_a(target)
    elif rtype == "AAAA":
        _validate_aaaa(target)
    elif rtype == "CNAME":
        _validate_hostname(target)
    elif rtype == "MX":
        _validate_hostname(target)
    elif rtype == "TXT":
        _validate_txt(target)
    elif rtype == "NS":
        _validate_hostname(target)
    elif rtype == "SRV":
        _validate_hostname(target)
    elif rtype == "PTR":
        _validate_hostname(target)
    else:
        raise ValueError(f"unsupported record type: {rtype}")


def validate_record_name(name: str) -> None:
    if not name:
        raise ValueError("record name is required")
    if name == "@":
        return
    if not DNS_NAME_RE.match(name):
        raise ValueError(f"invalid record name: {name}")


def validate_zone_name(name: str) -> None:
    if not name:
        raise ValueError("zone name is required")
    if not DNS_NAME_RE.match(name):
        raise ValueError(f"invalid zone name: {name}")


def validate_view_name(name: str) -> None:
    if not name:
        raise ValueError("view name is required")
    if len(name) > 63:
        raise ValueError(f"view name too long: {len(name)} characters")
    if not re.match(r"^[a-zA-Z0-9_-]+$", name):
        raise ValueError(f"view name contains invalid characters: {name}")


def validate_acl(acl: str) -> None:
    if not acl:
        raise ValueError("ACL expression is required")
    acl = acl.strip()
    if acl in ("any", "none", "localhost"):
        return
    for part in acl.split(";"):
        part = part.strip()
        if not part:
            continue
        if part in ("any", "none", "localhost"):
            continue
        if part.startswith("!"):
            part = part[1:].strip()
        if re.match(r"^[a-zA-Z0-9_.-]+$", part) and "/" not in part:
            continue
        try:
            ipaddress.ip_network(part, strict=False)
        except ValueError:
            if not ipaddress.ip_address(part):
                raise ValueError(f"invalid ACL entry: {part}")


def validate_ttl(ttl: int) -> None:
    if ttl < 1:
        raise ValueError(f"TTL must be positive, got {ttl}")
    if ttl > 2147483647:
        raise ValueError(f"TTL exceeds maximum value: {ttl}")


def _validate_a(target: str) -> None:
    try:
        addr = ipaddress.IPv4Address(target)
    except ipaddress.AddressValueError:
        raise ValueError(f"invalid IPv4 address: {target}")


def _validate_aaaa(target: str) -> None:
    try:
        addr = ipaddress.IPv6Address(target)
    except ipaddress.AddressValueError:
        raise ValueError(f"invalid IPv6 address: {target}")


def _validate_hostname(target: str) -> None:
    if not target:
        raise ValueError("hostname target is required")
    if not DNS_NAME_RE.match(target):
        raise ValueError(f"invalid hostname: {target}")


def _validate_txt(target: str) -> None:
    if not target:
        raise ValueError("TXT record value is required")
