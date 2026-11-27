from django.urls import path

from . import views

urlpatterns = [
    path("", views.beranda, name="beranda"),
    path("hasil/<int:pk>/", views.hasil, name="hasil"),
    path("asisten/", views.asisten, name="asisten"),
    path("asisten/kirim/", views.asisten_kirim, name="asisten_kirim"),
    path("riwayat/", views.riwayat, name="riwayat"),
    path("evaluasi/", views.evaluasi, name="evaluasi"),
    path("data-metode/", views.tentang, name="tentang"),
]
