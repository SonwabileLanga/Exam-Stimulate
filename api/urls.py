from django.urls import path
from . import views

urlpatterns = [
    path('fastapi/', views.fastapi_app, name='fastapi_app'),
]
