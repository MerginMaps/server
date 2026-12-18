# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

from flask import Flask

from .config import Configuration


def register(app: Flask):
    """Register mergin statistics module in Flask app (statistics report is served by console)"""
    app.config.from_object(Configuration)
