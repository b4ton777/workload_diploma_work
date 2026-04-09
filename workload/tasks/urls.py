from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    # Менеджер
    path('dashboard/', views.manager_dashboard, name='manager_dashboard'),
    path('create/', views.task_create, name='task_create'),
    path('<int:task_id>/', views.task_detail, name='task_detail'),
    path('<int:task_id>/edit/', views.task_edit, name='task_edit'),
    path('<int:parent_id>/subtask/', views.subtask_create, name='subtask_create'),
    path('subordinates/', views.subordinates_list, name='subordinates_list'),
    path('subordinates/<int:user_id>/', views.subordinate_detail, name='subordinate_detail'),
    path('employee-profile/<int:user_id>/', views.employee_profile, name='employee_profile'),

    # Аукцион
    path('auctions/', views.auction_list, name='auction_list'),
    path('auctions/<int:task_id>/', views.auction_detail, name='auction_detail'),
    path('auctions/<int:task_id>/resolve/', views.auction_resolve, name='auction_resolve'),

    # Сотрудник
    path('my-tasks/', views.employee_tasks, name='employee_tasks'),
    path('all/', views.task_list, name='task_list'),
]