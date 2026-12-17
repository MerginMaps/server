# Copyright (C) Lutra Consulting Limited
#
# SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import gevent
import psycogreen.gevent
import pytest
import sqlalchemy
from flask import request
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode
from unittest.mock import patch

from ..app import create_simple_app, GeventTimeoutMiddleware, db
from ..config import Configuration


@pytest.mark.parametrize("use_middleware", [True, False])
def test_use_middleware(use_middleware):
    """Test using middleware"""
    with patch.object(
        Configuration,
        "GEVENT_WORKER",
        use_middleware,
    ), patch.object(
        Configuration,
        "GEVENT_REQUEST_TIMEOUT",
        1,
    ):
        application = create_simple_app()

        def ping():
            gevent.sleep(Configuration.GEVENT_REQUEST_TIMEOUT + 1)
            return "pong"

        application.add_url_rule("/test", "ping", ping)
        app_context = application.app_context()
        app_context.push()

        assert (
            isinstance(application.wsgi_app, GeventTimeoutMiddleware) == use_middleware
        )
        # in case of gevent, dummy endpoint it set to time out
        assert application.test_client().get("/test").status_code == (
            504 if use_middleware else 200
        )


def test_catch_timeout():
    """Test proper handling of gevent timeout with db.session.rollback"""
    psycogreen.gevent.patch_psycopg()
    with patch.object(
        Configuration,
        "GEVENT_WORKER",
        True,
    ), patch.object(
        Configuration,
        "GEVENT_REQUEST_TIMEOUT",
        1,
    ):
        application = create_simple_app()

        def unhandled():
            try:
                db.session.execute(sqlalchemy.text("SELECT pg_sleep(1.1);"))
            finally:
                db.session.execute(sqlalchemy.text("SELECT 1;"))
            return ""

        def timeout():
            try:
                db.session.execute(sqlalchemy.text("SELECT pg_sleep(1.1);"))
            except gevent.timeout.Timeout:
                db.session.rollback()
                raise
            finally:
                db.session.execute(sqlalchemy.text("SELECT 1;"))
            return ""

        application.add_url_rule("/unhandled", "unhandled", unhandled)
        application.add_url_rule("/timeout", "timeout", timeout)
        app_context = application.app_context()
        app_context.push()

        assert application.test_client().get("/timeout").status_code == 504

        # in case of missing rollback sqlalchemy would raise error
        with pytest.raises(sqlalchemy.exc.PendingRollbackError):
            application.test_client().get("/unhandled")

        db.session.rollback()


@pytest.fixture
def timeout_app():
    """App with request timeout, /slow/<id> endpoint times out, /fast?slow_hook=1 times out in before_request"""
    with patch.object(Configuration, "GEVENT_WORKER", True), patch.object(
        Configuration, "GEVENT_REQUEST_TIMEOUT", 0.2
    ):
        application = create_simple_app()

        @application.before_request
        def slow_hook():
            if request.args.get("slow_hook"):
                gevent.sleep(1)

        @application.route("/slow/<int:item_id>")
        def slow(item_id):
            gevent.sleep(1)
            return "slow"

        @application.route("/fast")
        def fast():
            return "fast"

        yield application


def test_timeout_out_of_endpoint(timeout_app):
    """Timeout raised out of endpoint is handled by middleware"""
    client = timeout_app.test_client()
    assert client.get("/fast").status_code == 200
    assert client.get("/fast?slow_hook=1").status_code == 504


def test_timeout_otel_status_code(timeout_app):
    """Timeout is a regular response for after_request hooks, OTel span and HTTP metrics"""
    after_request_statuses = []

    @timeout_app.after_request
    def store_status(response):
        after_request_statuses.append(response.status_code)
        return response

    exporter = InMemorySpanExporter()
    tracer_provider = TracerProvider()
    tracer_provider.add_span_processor(SimpleSpanProcessor(exporter))
    reader = InMemoryMetricReader()
    FlaskInstrumentor.instrument_app(
        timeout_app,
        tracer_provider=tracer_provider,
        meter_provider=MeterProvider(metric_readers=[reader]),
    )

    assert timeout_app.test_client().get("/slow/1").status_code == 504
    assert after_request_statuses == [504]

    (span,) = exporter.get_finished_spans()
    assert span.name == "GET /slow/<int:item_id>"
    assert span.attributes["http.status_code"] == 504
    assert span.status.status_code == StatusCode.ERROR

    (point,) = [
        point
        for resource_metrics in reader.get_metrics_data().resource_metrics
        for scope_metrics in resource_metrics.scope_metrics
        for metric in scope_metrics.metrics
        if metric.name == "http.server.duration"
        for point in metric.data.data_points
    ]
    assert point.attributes["http.status_code"] == 504
    assert point.attributes["http.target"] == "/slow/<int:item_id>"
