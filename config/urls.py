from django.urls import path
from notes import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/health", views.health),
    path("api/register", views.register),
    path("api/login", views.login_view),
    path("api/notes", views.notes_collection),
    path("api/notes/<int:pk>", views.note_detail),
]
