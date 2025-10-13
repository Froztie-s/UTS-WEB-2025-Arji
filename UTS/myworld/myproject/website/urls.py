from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="student-dashboard"),
    path("register/", views.registration_public, name="register"),
    path("register/details/", views.registration_details, name="register-details"),
    path("student/registration/", views.registration_view, name="student-registration"),
    path("student/placement/", views.placement_view, name="student-placement"),
    path("student/reports/new/", views.report_new, name="report-new"),
    path("jobs/", views.jobs_list, name="jobs-list"),
    path("student/applications/", views.my_applications, name="my-applications"),
    path("student/certificate/", views.certificate_view, name="student-certificate"),
    path("supervisor/", views.supervisor_root, name="supervisor-root"),
    path("supervisor/dashboard/", views.supervisor_dashboard, name="supervisor-dashboard"),
    path("supervisor/reports/", views.supervisor_reports, name="supervisor-reports"),
    path("supervisor/evaluations/", views.supervisor_evaluations, name="supervisor-evaluations"),
    path("supervisor/evaluations/form/", views.supervisor_evaluation_form, name="supervisor-evaluation-form"),
]

