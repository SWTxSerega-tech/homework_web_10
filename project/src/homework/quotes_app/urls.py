from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from . import views

urlpatterns = [
    path('', views.main_view, name='main'),
    path('author/<str:author_id>/', views.author_detail, name='author_detail'),
    path('register/', views.register_view, name='register'),
    path('login/', LoginView.as_view(template_name='quotes_app/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('add-author/', views.add_author, name='add_author'),
    path('add-quote/', views.add_quote, name='add_quote'),
    path('scrape/', views.scrape_quotes, name='scrape_quotes'),
]