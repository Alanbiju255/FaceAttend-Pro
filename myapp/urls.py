from django.urls import path
from . import views
urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('save-face-capture/', views.save_face_capture, name='save_face_capture'),
    path('mark-attendance/', views.mark_attendance, name='mark_attendance'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('edit-profile/', views.edit_profile, name='edit_profile'),

    # Admin Panel
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/users/', views.admin_users, name='admin_users'),
    path('admin-panel/settings/', views.admin_settings, name='admin_settings'),
    path('admin-panel/delete-attendance/<int:att_id>/', views.delete_attendance, name='delete_attendance'),
    path('admin-panel/delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('admin-panel/edit-user/<int:user_id>/', views.admin_edit_user, name='admin_edit_user'),
    path('admin-panel/send-reports/', views.send_reports, name='send_reports'),
    path('admin-panel/student-attendance/<int:student_id>/', views.admin_student_attendance, name='admin_student_attendance'),
]