from django.urls import path

from trenes import views

urlpatterns = [
    path("api/v1/lotes/<str:codigo>/trenes", views.TrenesView.as_view()),
    path("api/v1/lotes/<str:codigo>/racimos-en-pie", views.RacimosEnPieView.as_view()),
    path("", views.pantalla_recibidor, name="recibidor"),
]
