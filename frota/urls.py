# frota/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('', views.dashboard, name='dashboard'),

    path('secretarias/', views.secretarias_list_create, name='secretarias'),
    path('secretarias/<int:pk>/editar/', views.secretaria_update_responsavel, name='secretaria_editar'),

    path('veiculos/', views.veiculos_list_create, name='veiculos'),

    path('abastecimentos/', views.abastecimentos_create_list, name='abastecimentos'),

    path('relatorio/pdf/', views.report_pdf, name='report_pdf'),
]
