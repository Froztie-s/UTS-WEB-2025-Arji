from django.contrib import admin

from .models import (
    Certificate,
    JobPosting,
    Placement,
    Profile,
    ProgressReport,
    ReminderLog,
    StudentJobApplication,
    StudentProfile,
    SupervisorEvaluation,
)

admin.site.register(Profile)
admin.site.register(StudentProfile)
admin.site.register(Placement)
admin.site.register(ProgressReport)
admin.site.register(SupervisorEvaluation)
admin.site.register(JobPosting)
admin.site.register(StudentJobApplication)
admin.site.register(ReminderLog)
admin.site.register(Certificate)
