from django.urls import path

from .views import AnalyzeView, RoutesView

urlpatterns = [
    path("routes/", RoutesView.as_view()),
    path("analyze/", AnalyzeView.as_view()),
]
