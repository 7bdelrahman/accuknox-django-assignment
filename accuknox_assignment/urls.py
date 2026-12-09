from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("signals_demo.urls")),
    path("", include("shapes.urls")),
]
