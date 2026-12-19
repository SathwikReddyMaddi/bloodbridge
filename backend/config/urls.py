from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from bridge import api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path(
        "api/v1/",
        include(
            [
                path("auth/<slug:action>/", api.auth),
                path("public/", api.public),
                path("dashboard/", api.dashboard),
                path("donors/profile/", api.profile),
                path("requests/", api.requests),
                path("requests/<uuid:pk>/<slug:action>/", api.act),
                path("notifications/read-all/", api.read),
                path("health/<slug:action>/", api.health),
            ]
        ),
    ),
]
