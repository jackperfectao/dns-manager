import pytest
from app.bind.record import (
    validate_record,
    validate_record_type,
    validate_record_name,
    validate_zone_name,
    validate_view_name,
    validate_acl,
    validate_ttl,
    VALID_RECORD_TYPES,
)


class TestValidateARecord:
    @pytest.mark.parametrize(
        "target",
        [
            "192.168.1.1",
            "127.0.0.1",
            "0.0.0.0",
            "10.0.0.1",
        ],
    )
    def test_valid(self, target):
        validate_record("A", target)

    @pytest.mark.parametrize(
        "target",
        [
            "2001:db8::1",
            "not-an-ip",
            "999.999.999.999",
            "",
        ],
    )
    def test_invalid(self, target):
        with pytest.raises(ValueError):
            validate_record("A", target)


class TestValidateAAAARecord:
    @pytest.mark.parametrize(
        "target",
        [
            "2001:db8::1",
            "2001:0db8:0000:0000:0000:0000:0000:0001",
            "::1",
        ],
    )
    def test_valid(self, target):
        validate_record("AAAA", target)

    @pytest.mark.parametrize(
        "target",
        [
            "192.168.1.1",
            "not-an-ip",
            "",
        ],
    )
    def test_invalid(self, target):
        with pytest.raises(ValueError):
            validate_record("AAAA", target)


class TestValidateCNAME:
    @pytest.mark.parametrize(
        "target",
        [
            "www.example.com.",
            "cdn.example.com",
            "origin",
        ],
    )
    def test_valid(self, target):
        validate_record("CNAME", target)

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record("CNAME", "")


class TestValidateMX:
    def test_valid(self):
        validate_record("MX", "mail.example.com.")

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record("MX", "")


class TestValidateTXT:
    @pytest.mark.parametrize(
        "target",
        [
            "v=spf1 include:_spf.example.com ~all",
            "v=DKIM1; k=rsa; p=MIGfMA0GCSqGSIb3DQEBAQUAA4GN",
        ],
    )
    def test_valid(self, target):
        validate_record("TXT", target)

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record("TXT", "")


class TestValidateNS:
    def test_valid(self):
        validate_record("NS", "ns1.example.com.")

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record("NS", "")


class TestValidateSRV:
    def test_valid(self):
        validate_record("SRV", "sip.example.com.")

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record("SRV", "")


class TestValidatePTR:
    def test_valid(self):
        validate_record("PTR", "host.example.com.")

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record("PTR", "")


def test_unsupported_record_type():
    with pytest.raises(ValueError):
        validate_record("INVALID", "anything")


class TestValidateZoneName:
    @pytest.mark.parametrize(
        "name",
        [
            "example.com",
            "example.com.",
            "sub.example.com",
            "my-domain.com",
        ],
    )
    def test_valid(self, name):
        validate_zone_name(name)

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_zone_name("")


class TestValidateViewName:
    @pytest.mark.parametrize(
        "name",
        [
            "internal",
            "view_1",
            "my-view",
            "view123",
        ],
    )
    def test_valid(self, name):
        validate_view_name(name)

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_view_name("")

    def test_too_long(self):
        with pytest.raises(ValueError):
            validate_view_name("a" * 64)

    @pytest.mark.parametrize(
        "name",
        [
            "view.name",
            "view name",
        ],
    )
    def test_invalid_chars(self, name):
        with pytest.raises(ValueError):
            validate_view_name(name)


class TestValidateACL:
    @pytest.mark.parametrize(
        "acl",
        [
            "any",
            "none",
            "localhost",
            "10.0.0.0/8",
            "10.0.0.0/8;192.168.0.0/16",
            "192.168.1.1",
        ],
    )
    def test_valid(self, acl):
        validate_acl(acl)

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_acl("")

    def test_invalid(self):
        with pytest.raises(ValueError):
            validate_acl("not@valid!!!")


class TestValidateTTL:
    @pytest.mark.parametrize(
        "ttl",
        [
            300,
            3600,
            2147483647,
            1,
        ],
    )
    def test_valid(self, ttl):
        validate_ttl(ttl)

    @pytest.mark.parametrize(
        "ttl",
        [
            0,
            -1,
            2147483648,
        ],
    )
    def test_invalid(self, ttl):
        with pytest.raises(ValueError):
            validate_ttl(ttl)


class TestValidateRecordName:
    @pytest.mark.parametrize(
        "name",
        [
            "@",
            "www",
            "mail.sub",
            "my-host",
        ],
    )
    def test_valid(self, name):
        validate_record_name(name)

    def test_empty(self):
        with pytest.raises(ValueError):
            validate_record_name("")
