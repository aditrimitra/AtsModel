from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Admin
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/mark-attendance/', views.mark_attendance_view, name='mark_attendance'),
    path('admin/add-subject/', views.add_subject_view, name='add_subject'),
    path('admin/students/', views.admin_students, name='admin_students'),

    # Student
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/send-query/', views.send_query, name='send_query'),
]
