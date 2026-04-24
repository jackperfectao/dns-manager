from app.bind.zone_file import (
    generate_zone_file,
    next_soa_serial,
    ensure_trailing_dot,
    quote_txt,
    format_admin_email,
)


class TestGenerateZoneFile:
    def test_basic_zone_file(self):
        records = [
            {"name": "@", "type": "A", "ttl": 300, "target": "192.168.1.1"},
            {"name": "www", "type": "A", "ttl": 300, "target": "192.168.1.10"},
            {"name": "cdn", "type": "CNAME", "ttl": 3600, "target": "origin.example.com."},
            {"name": "@", "type": "MX", "ttl": 3600, "target": "mail.example.com.", "priority": 10},
            {"name": "@", "type": "TXT", "ttl": 3600, "target": "v=spf1 ~all"},
            {"name": "@", "type": "NS", "ttl": 86400, "target": "ns1.example.com."},
            {"name": "ipv6", "type": "AAAA", "ttl": 300, "target": "2001:db8::1"},
        ]

        output = generate_zone_file(
            "example.com",
            "ns1.example.com",
            "admin@example.com",
            2025010101,
            3600,
            900,
            604800,
            86400,
            3600,
            records,
        )

        assert "$TTL 3600" in output
        assert "$ORIGIN example.com." in output
        assert "2025010101" in output
        assert "192.168.1.1" in output
        assert "192.168.1.10" in output
        assert "origin.example.com." in output
        assert "mail.example.com." in output
        assert '"v=spf1 ~all"' in output
        assert "ns1.example.com." in output
        assert "2001:db8::1" in output


class TestNextSOASerial:
    def test_always_increments(self):
        for serial in [0, 1, 100, 2025010101, 2025010199]:
            next_val = next_soa_serial(serial)
            assert next_val > serial, f"next_soa_serial({serial}) = {next_val}, expected > {serial}"


class TestEnsureTrailingDot:
    def test_adds_dot(self):
        assert ensure_trailing_dot("example.com") == "example.com."

    def test_keeps_dot(self):
        assert ensure_trailing_dot("example.com.") == "example.com."

    def test_empty(self):
        assert ensure_trailing_dot("") == ""

    def test_single_label(self):
        assert ensure_trailing_dot("ns1") == "ns1."


class TestQuoteTXT:
    def test_simple(self):
        assert quote_txt("hello") == '"hello"'

    def test_escapes_quotes(self):
        assert quote_txt('hello "world"') == '"hello \\"world\\""'

    def test_spf(self):
        assert quote_txt("v=spf1 ~all") == '"v=spf1 ~all"'


class TestFormatAdminEmail:
    def test_email_format(self):
        assert format_admin_email("admin@example.com") == "admin.example.com."

    def test_hostmaster(self):
        assert format_admin_email("hostmaster@example.com") == "hostmaster.example.com."

    def test_no_at_sign(self):
        assert format_admin_email("admin.example.com") == "admin.example.com."
