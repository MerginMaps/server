# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import shutil
import socket
import ssl
import subprocess
import threading
from unittest.mock import patch

import pytest

from ..app import mail
from ..mail import VerifyingConnection, VerifyingMail


def _mail_state(**config):
    return VerifyingMail().init_mail(
        {"MAIL_SERVER": "smtp.example.com", "MAIL_PORT": 587, **config}
    )


def _assert_verifying(context):
    assert isinstance(context, ssl.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_app_uses_verifying_mail():
    assert isinstance(mail, VerifyingMail)


def test_starttls_verifies_certificate():
    state = _mail_state(MAIL_USE_TLS=True, MAIL_USE_SSL=False)
    with patch("mergin.mail.smtplib.SMTP") as smtp:
        VerifyingConnection(state).configure_host()

    smtp.assert_called_once_with("smtp.example.com", 587)
    smtp.return_value.starttls.assert_called_once()
    _assert_verifying(smtp.return_value.starttls.call_args.kwargs["context"])


def test_ssl_verifies_certificate():
    state = _mail_state(MAIL_USE_TLS=False, MAIL_USE_SSL=True, MAIL_PORT=465)
    with patch("mergin.mail.smtplib.SMTP_SSL") as smtp_ssl:
        VerifyingConnection(state).configure_host()

    assert smtp_ssl.call_args.args == ("smtp.example.com", 465)
    _assert_verifying(smtp_ssl.call_args.kwargs["context"])
    smtp_ssl.return_value.starttls.assert_not_called()


def test_plain_smtp_and_login():
    state = _mail_state(
        MAIL_USE_TLS=False, MAIL_USE_SSL=False, MAIL_USERNAME="u", MAIL_PASSWORD="p"
    )
    with patch("mergin.mail.smtplib.SMTP") as smtp:
        VerifyingConnection(state).configure_host()

    smtp.return_value.starttls.assert_not_called()
    smtp.return_value.login.assert_called_once_with("u", "p")


@pytest.fixture
def tls_smtp_server(tmp_path):
    """Implicit-TLS server for localhost with a self-signed certificate that is not
    in the system CA store. Yields (port, cert_file)."""
    if not shutil.which("openssl"):
        pytest.skip("openssl CLI not available")
    cert, key = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key), "-out", str(cert), "-days", "1",
            "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost",
        ],
        check=True,
        capture_output=True,
    )  # fmt: skip
    server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_ctx.load_cert_chain(cert, key)

    listener = socket.create_server(("127.0.0.1", 0))
    listener.settimeout(5)

    def serve():
        try:
            conn, _ = listener.accept()
            with server_ctx.wrap_socket(conn, server_side=True) as tls:
                tls.sendall(b"220 localhost ESMTP\r\n")
                tls.recv(1024)  # wait for QUIT / close
        except (ssl.SSLError, OSError):
            pass

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    yield listener.getsockname()[1], str(cert)
    listener.close()
    thread.join(timeout=5)


def test_untrusted_certificate_is_rejected(tls_smtp_server):
    port, _ = tls_smtp_server
    state = _mail_state(
        MAIL_SERVER="localhost", MAIL_PORT=port, MAIL_USE_TLS=False, MAIL_USE_SSL=True
    )
    with pytest.raises(ssl.SSLCertVerificationError):
        VerifyingConnection(state).configure_host()


def test_certificate_trusted_via_ssl_cert_file(tls_smtp_server, monkeypatch):
    """A private CA can be trusted with the standard SSL_CERT_FILE env variable."""
    port, cert_file = tls_smtp_server
    monkeypatch.setenv("SSL_CERT_FILE", cert_file)
    state = _mail_state(
        MAIL_SERVER="localhost", MAIL_PORT=port, MAIL_USE_TLS=False, MAIL_USE_SSL=True
    )
    host = VerifyingConnection(state).configure_host()
    host.close()
