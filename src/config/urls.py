"""URL configuration for lab_inet_test project."""

from django.contrib import admin
from django.urls import include, path
from dmr.openapi import OpenAPIConfig, build_schema
from dmr.openapi.views import OpenAPIJsonView, SwaggerView
from dmr.plugins.msgspec import MsgspecSerializer
from dmr.routing import Router, build_404_handler, build_500_handler, path as dmr_path

from apps.contact.controllers.contact import (
    ContactController,
    HealthController,
    MetricsController,
)
from apps.site.views import index

api_router = Router(
    'api/',
    [
        dmr_path('contact/', ContactController.as_view(), name='contact'),
        dmr_path('health/', HealthController.as_view(), name='health'),
        dmr_path('metrics/', MetricsController.as_view(), name='metrics'),
    ],
    tags=['contact'],
)

openapi_config = OpenAPIConfig(
    title='Lab Inet Contact API',
    version='1.0.0',
    description='Backend API для лендинга-портфолио с AI-обработкой обращений.',
)
openapi_schema = build_schema(api_router, config=openapi_config)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', index, name='index'),
    path(api_router.prefix, include((api_router.urls, 'api'), namespace='api')),
    path(
        'docs/openapi.json',
        OpenAPIJsonView.as_view(schema=openapi_schema),
        name='openapi-json',
    ),
    path(
        'docs/swagger/',
        SwaggerView.as_view(schema=openapi_schema),
        name='swagger',
    ),
]

handler404 = build_404_handler(api_router.prefix, serializer=MsgspecSerializer)
handler500 = build_500_handler(api_router.prefix, serializer=MsgspecSerializer)
