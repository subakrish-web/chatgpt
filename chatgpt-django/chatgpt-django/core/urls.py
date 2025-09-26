from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'threads'

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='auth/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('threads/', views.thread_list, name='list'),
    path('threads/create/', views.thread_create, name='create'),
    path('threads/<int:thread_id>/', views.thread_detail, name='detail'),
    path('threads/<int:thread_id>/send/', views.send_message, name='send'),
    path('threads/<int:thread_id>/upload/', views.upload_documents, name='upload'),
    path('threads/<int:thread_id>/delete/', views.thread_delete, name='delete'),
]



