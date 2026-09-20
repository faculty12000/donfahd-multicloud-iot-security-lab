"""Create a local-only PKI; existing complete identities are never overwritten."""

from __future__ import annotations

import argparse
import ipaddress
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

ROOT = Path(__file__).resolve().parents[1]
IDENTITIES = ("broker", "device01", "device02", "gateway", "security-tester", "nodered")


def write_private(path: Path, key: rsa.RSAPrivateKey) -> None:
    # O_EXCL protects an existing identity, and POSIX creation starts private.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(key.private_bytes(serialization.Encoding.PEM,
                                      serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))


def generate(output: Path, extra_dns: list[str] | None = None) -> list[str]:
    output.mkdir(parents=True, exist_ok=True)
    ca_key_path, ca_path = output / "ca.key", output / "ca.crt"
    if ca_key_path.exists() != ca_path.exists():
        raise ValueError("Incomplete CA pair: restore the missing file or use a new output directory")
    now = datetime.now(timezone.utc)
    generated: list[str] = []
    if ca_path.exists():
        ca_key = serialization.load_pem_private_key(ca_key_path.read_bytes(), password=None)
        ca = x509.load_pem_x509_certificate(ca_path.read_bytes())
        if not isinstance(ca_key, rsa.RSAPrivateKey):
            raise ValueError("Expected RSA CA key")
        if ca.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) != ca_key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo):
            raise ValueError("CA certificate and private key do not match")
        if ca.not_valid_after_utc <= now:
            raise ValueError("CA has expired: archive certificates and generate a fresh local PKI")
        ca.extensions.get_extension_for_class(x509.SubjectKeyIdentifier)
        ca.extensions.get_extension_for_class(x509.AuthorityKeyIdentifier)
    else:
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "DonFahd Local Lab CA")])
        ca = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
              .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now - timedelta(minutes=5))
              .not_valid_after(now + timedelta(days=3650))
              .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
              .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
              .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False,
                                          key_encipherment=False, data_encipherment=False,
                                          key_agreement=False, key_cert_sign=True, crl_sign=True,
                                          encipher_only=False, decipher_only=False), critical=True)
              .sign(ca_key, hashes.SHA256()))
        write_private(ca_key_path, ca_key)
        ca_path.write_bytes(ca.public_bytes(serialization.Encoding.PEM))
        generated.append("ca")
    for identity in IDENTITIES:
        key_path, cert_path = output / f"{identity}.key", output / f"{identity}.crt"
        if key_path.exists() or cert_path.exists():
            if not (key_path.exists() and cert_path.exists()):
                raise ValueError(f"Incomplete {identity} pair: restore it or use a new directory")
            existing = x509.load_pem_x509_certificate(cert_path.read_bytes())
            existing.verify_directly_issued_by(ca)
            existing.extensions.get_extension_for_class(x509.AuthorityKeyIdentifier)
            existing_key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
            if existing.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo) != existing_key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo):
                raise ValueError(f"{identity} certificate and key do not match")
            if existing.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value != identity:
                raise ValueError(f"{identity} certificate has an unexpected identity")
            if existing.not_valid_after_utc <= now:
                raise ValueError(f"{identity} certificate expired: archive and renew this pair")
            continue
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, identity)])
        builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(ca.subject)
                   .public_key(key.public_key()).serial_number(x509.random_serial_number())
                   .not_valid_before(now - timedelta(minutes=5))
                   .not_valid_after(min(now + timedelta(days=365), ca.not_valid_after_utc))
                   .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                   .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
                   .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
                   .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False,
                                               key_encipherment=True, data_encipherment=False,
                                               key_agreement=False, key_cert_sign=False,
                                               crl_sign=False, encipher_only=False,
                                               decipher_only=False), critical=True)
                   .add_extension(x509.ExtendedKeyUsage([
                       ExtendedKeyUsageOID.SERVER_AUTH if identity == "broker"
                       else ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False))
        if identity == "broker":
            names = [x509.DNSName(name) for name in ("localhost", "mosquitto-secure", *(extra_dns or []))]
            names += [x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                      x509.IPAddress(ipaddress.ip_address("::1"))]
            builder = builder.add_extension(x509.SubjectAlternativeName(names), critical=False)
        cert = builder.sign(ca_key, hashes.SHA256())
        write_private(key_path, key)
        cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        generated.append(identity)
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "mqtt" / "certificates")
    parser.add_argument("--broker-dns", action="append", default=[], help="Extra broker SAN for a private lab hostname")
    args = parser.parse_args()
    generated = generate(args.output, args.broker_dns)
    print("Created: " + ", ".join(generated) if generated else "Existing local certificates validated; no files changed")


if __name__ == "__main__":
    main()
