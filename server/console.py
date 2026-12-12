# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

# Standalone admin console backend, run with: gunicorn --config config.py console:application

from mergin.config import Configuration as MainConfig

if MainConfig.GEVENT_WORKER:
    import gevent.monkey
    import psycogreen.gevent

    gevent.monkey.patch_all()
    psycogreen.gevent.patch_psycopg()

from mergin.console.app import create_console_app
from mergin.otel.app import register as register_otel

MainConfig.SERVER_TYPE = "ce"

application = create_console_app()
register_otel(application)
