# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import smtplib
import ssl

from flask import current_app
from flask_mail import Connection, Mail


class VerifyingConnection(Connection):
    """Flask-Mail connection that verifies the SMTP server certificate.

    Flask-Mail (0.10.0) calls smtplib.SMTP.starttls() and smtplib.SMTP_SSL() without
    an SSL context, so smtplib falls back to one that accepts any certificate for any
    host name. Here both paths use ssl.create_default_context(), which checks the
    certificate chain against the system CA store (or SSL_CERT_FILE / SSL_CERT_DIR)
    and the host name against MAIL_SERVER.
    """

    def configure_host(self) -> smtplib.SMTP | smtplib.SMTP_SSL:
        context = ssl.create_default_context()
        host: smtplib.SMTP | smtplib.SMTP_SSL

        if self.mail.use_ssl:
            host = smtplib.SMTP_SSL(self.mail.server, self.mail.port, context=context)
        else:
            host = smtplib.SMTP(self.mail.server, self.mail.port)

        host.set_debuglevel(int(self.mail.debug))

        if self.mail.use_tls:
            host.starttls(context=context)

        if self.mail.username and self.mail.password:
            host.login(self.mail.username, self.mail.password)

        return host


class VerifyingMail(Mail):
    """Flask-Mail extension whose connections verify the server certificate."""

    def connect(self) -> VerifyingConnection:
        app = getattr(self, "app", None) or current_app
        try:
            return VerifyingConnection(app.extensions["mail"])
        except KeyError as err:
            raise RuntimeError(
                "The current application was not configured with Flask-Mail"
            ) from err
