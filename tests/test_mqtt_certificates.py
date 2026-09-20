from cryptography import x509
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
import pytest

from scripts.generate_certs import IDENTITIES, generate


def test_certificates_have_unique_identities_and_are_idempotent(tmp_path):
    assert "ca" in generate(tmp_path)
    original_key = (tmp_path / "ca.key").read_bytes()
    ca = x509.load_pem_x509_certificate((tmp_path / "ca.crt").read_bytes())
    serials = set()
    for identity in IDENTITIES:
        cert = x509.load_pem_x509_certificate((tmp_path / f"{identity}.crt").read_bytes())
        cert.verify_directly_issued_by(ca)
        assert cert.extensions.get_extension_for_class(x509.AuthorityKeyIdentifier).value.key_identifier
        assert cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value == identity
        serials.add(cert.serial_number)
        eku = cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
        assert (ExtendedKeyUsageOID.SERVER_AUTH if identity == "broker" else ExtendedKeyUsageOID.CLIENT_AUTH) in eku
    assert len(serials) == len(IDENTITIES)
    broker = x509.load_pem_x509_certificate((tmp_path / "broker.crt").read_bytes())
    names = broker.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert "localhost" in names.get_values_for_type(x509.DNSName)
    assert "mosquitto-secure" in names.get_values_for_type(x509.DNSName)
    assert generate(tmp_path) == []
    assert (tmp_path / "ca.key").read_bytes() == original_key
    (tmp_path / "device01.key").write_bytes((tmp_path / "device02.key").read_bytes())
    with pytest.raises(ValueError, match="do not match"):
        generate(tmp_path)
