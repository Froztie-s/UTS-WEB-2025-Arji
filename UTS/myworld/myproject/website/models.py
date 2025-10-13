import secrets
from django.db import models
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

User = get_user_model()

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta: abstract = True

class StudentProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    nim = models.CharField(max_length=20, unique=True)
    program_studi = models.CharField(max_length=100)
    angkatan = models.IntegerField()
    outlook_email = models.EmailField()
    wa = models.CharField(max_length=30, blank=True)
    konsultasi_proof = models.FileField(upload_to="consultation/", null=True, blank=True)
    sptjm_file = models.FileField(upload_to="sptjm/", null=True, blank=True)
    cv_file = models.FileField(upload_to="cv/", null=True, blank=True)
    portfolio_file = models.FileField(upload_to="portfolio/", null=True, blank=True)

    def has_required_documents(self):
        return bool(self.cv_file and self.konsultasi_proof and self.sptjm_file)

    def missing_documents(self):
        missing = []
        if not self.cv_file:
            missing.append("CV")
        if not self.konsultasi_proof:
            missing.append("Consultation proof")
        if not self.sptjm_file:
            missing.append("SPTJM")
        return missing

    def __str__(self):
        return f"{self.user.username} - {self.nim}"



class Profile(models.Model):
    """Lightweight profile to store a user's role when not using a custom user model."""
    ROLE_STUDENT = 'student'
    ROLE_SUPERVISOR = 'supervisor'
    ROLE_ADMIN = 'admin'

    ROLE_CHOICES = [
        (ROLE_STUDENT, 'Student'),
        (ROLE_SUPERVISOR, 'Supervisor'),
        (ROLE_ADMIN, 'Admin'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)

    def __str__(self):
        return f"{self.user.username} â€¢ {self.role}"


class Placement(TimeStampedModel):
    student = models.OneToOneField(User, on_delete=models.CASCADE)
    company = models.CharField(max_length=150)
    position = models.CharField(max_length=120)
    address = models.TextField(blank=True)
    business_field = models.CharField(max_length=120, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    supervisor_name = models.CharField(max_length=120)
    supervisor_email = models.EmailField()
    supervisor_wa = models.CharField(max_length=30, blank=True)
    acceptance_letter = models.FileField(upload_to="acceptance/")
    def __str__(self): return f"{self.student.username} @ {self.company}"

class ProgressReport(TimeStampedModel):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="progress_reports")
    month = models.DateField(help_text="Gunakan tanggal pertama bulan pelaporan")
    company_profile = models.TextField(blank=True)
    jobdesk = models.TextField(blank=True)
    work_environment = models.TextField(blank=True)
    applied_lessons = models.TextField(blank=True)
    missing_lessons = models.TextField(blank=True)
    summary = models.TextField(blank=True)
    file = models.FileField(upload_to="progress/", null=True, blank=True)

    class Meta:
        unique_together = ("student", "month")
        indexes = [models.Index(fields=["student", "month"])]

    def __str__(self):
        return f"{self.student.username} • {self.month}"


class SupervisorEvaluation(TimeStampedModel):
    KIND = (("UTS", "UTS"), ("UAS", "UAS"))
    kind = models.CharField(max_length=3, choices=KIND)
    placement = models.ForeignKey(Placement, on_delete=models.CASCADE, related_name="evaluations")
    token = models.CharField(max_length=64, unique=True)  # magic-link
    submitted_at = models.DateTimeField(null=True, blank=True)
    data = models.JSONField(default=dict, blank=True)
    class Meta: indexes = [models.Index(fields=["placement", "kind"])]
    def __str__(self): return f"{self.placement.student.username} â€¢ {self.kind}"

class JobPosting(models.Model):
    company_name = models.CharField(max_length=150)
    title = models.CharField(max_length=150)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    deadline = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    posted_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="posted_jobs")
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.company_name} â€¢ {self.title}"

class StudentJobApplication(models.Model):
    STATUS = (("APPLIED","Applied"),("SHORTLISTED","Shortlisted"),("ACCEPTED","Accepted"),("REJECTED","Rejected"))
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="job_applications")
    job = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=12, choices=STATUS, default="APPLIED")
    submitted_cv = models.FileField(upload_to="applications/cv/", null=True, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: unique_together = ("student", "job")
    def __str__(self): return f"{self.student.username} â†’ {self.job.title} ({self.status})"

class ReminderLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    kind = models.CharField(max_length=32)          # PLACEMENT_PENDING / REPORT_DUE / EVAL_MISSING
    period = models.DateField(null=True, blank=True)
    meta = models.JSONField(default=dict, blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    class Meta: indexes = [models.Index(fields=["user","kind","period"])]
    def __str__(self): return f"{self.user.username} â€¢ {self.kind} â€¢ {self.period or '-'}"

class Certificate(TimeStampedModel):
    student = models.OneToOneField(User, on_delete=models.CASCADE)
    pdf = models.FileField(upload_to="certificates/", null=True, blank=True)
    def __str__(self): return f"Certificate â€¢ {self.student.username}"

@receiver(post_save, sender=Placement)
def create_eval_tokens(sender, instance, created, **kwargs):
    for k in ("UTS","UAS"):
        SupervisorEvaluation.objects.get_or_create(
            placement=instance, kind=k,
            defaults={"token": secrets.token_urlsafe(32)}
        )


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)

