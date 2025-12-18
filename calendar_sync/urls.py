from django.urls import path
from . import views

app_name = 'calendar_sync'

urlpatterns = [
    path('authorize/', views.oauth_authorize, name='authorize'),
    path('oauth2callback/', views.oauth_callback, name='callback'),
    path('status/', views.calendar_status, name='status'),
]
