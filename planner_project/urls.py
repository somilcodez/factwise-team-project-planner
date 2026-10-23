from django.urls import path
from planner.views import api_root, dispatch

urlpatterns = [
    path("", api_root),
    path("api/<str:resource>/<str:action>/", dispatch),
]
