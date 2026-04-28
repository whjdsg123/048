from django.urls import path
from . import views

app_name = 'submissions'

urlpatterns = [
    path('', views.submission_list, name='submission_list'),
    path('<int:pk>/', views.submission_detail, name='submission_detail'),
    path('submit/<int:problem_id>/', views.submit_code, name='submit_code'),
    path('my/', views.my_submissions, name='my_submissions'),
    path('<int:pk>/rejudge/', views.rejudge_submission, name='rejudge_submission'),
]
