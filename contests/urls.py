from django.urls import path
from . import views

app_name = 'contests'

urlpatterns = [
    path('', views.contest_list, name='contest_list'),
    path('<int:pk>/', views.contest_detail, name='contest_detail'),
    path('create/', views.contest_create, name='contest_create'),
    path('<int:pk>/edit/', views.contest_edit, name='contest_edit'),
    path('<int:pk>/register/', views.contest_register, name='contest_register'),
    path('<int:pk>/rankings/', views.contest_rankings, name='contest_rankings'),
    path('<int:pk>/my-submissions/', views.contest_my_submissions, name='contest_my_submissions'),
    path('<int:contest_pk>/problem/<int:problem_order>/', views.contest_problem_detail, name='contest_problem_detail'),
    path('<int:contest_pk>/submit/<int:problem_order>/', views.contest_submit, name='contest_submit'),
]
