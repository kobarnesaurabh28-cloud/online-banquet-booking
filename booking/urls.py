from django.contrib.auth import views as auth
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("register/", views.register, name="register"),
    path("login/", auth.LoginView.as_view(template_name="booking/login.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("book/", views.book, name="book"),
    path("bookings/", views.my_bookings, name="my_bookings"),
    path("bookings/<int:pk>/cancel/", views.cancel, name="cancel"),
    path("manage/", views.manage_bookings, name="manage_bookings"),
    path("manage/<int:pk>/status/", views.set_status, name="set_status"),
    path("manage/<str:kind>/", views.catalog, name="catalog"),
    path("manage/<str:kind>/<int:pk>/", views.catalog, name="catalog_edit"),
]