from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home_and_stats, name="home"),
    path("submit/", views.submit_complaint, name="submit_complaint"),
    path("track/", views.track_complaint, name="track_complaint"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("complaint/<int:pk>/update/", views.update_complaint, name="update_complaint"),
    path(
            "login/",
            auth_views.LoginView.as_view(template_name="registration/login.html"),
            name="login",
        ),
        path("logout/", auth_views.LogoutView.as_view(next_page="home"), name="logout"),
]

