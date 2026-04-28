from django.urls import path
from . import views

app_name = 'discussions'

urlpatterns = [
    path('', views.discussion_list, name='discussion_list'),
    path('<int:pk>/', views.discussion_detail, name='discussion_detail'),
    path('create/', views.discussion_create, name='discussion_create'),
    path('<int:pk>/edit/', views.discussion_edit, name='discussion_edit'),
    path('<int:pk>/like/', views.discussion_like, name='discussion_like'),
    
    path('solutions/', views.solution_list, name='solution_list'),
    path('solutions/<int:pk>/', views.solution_detail, name='solution_detail'),
    path('solutions/create/', views.solution_create, name='solution_create'),
    path('solutions/<int:pk>/edit/', views.solution_edit, name='solution_edit'),
    path('solutions/<int:pk>/like/', views.solution_like, name='solution_like'),
]
