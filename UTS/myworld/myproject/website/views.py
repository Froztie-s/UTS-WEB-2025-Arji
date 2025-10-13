from datetime import date

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.db.models import Q
from django.urls import reverse

from .forms import (
    RegistrationStep1Form,
    RegistrationStep2Form,
    StudentDocumentUploadForm,
    PlacementForm,
    ProgressReportForm,
    SupervisorEvaluationForm,
)
from .models import (
    Certificate,
    Placement,
    Profile,
    ProgressReport,
    StudentProfile,
    SupervisorEvaluation,
)

User = get_user_model()

@login_required
def dashboard(request):
    user_profile = getattr(request.user, "profile", None)
    if user_profile:
        if user_profile.role == Profile.ROLE_ADMIN:
            return redirect("admin-dashboard")
        if user_profile.role == Profile.ROLE_SUPERVISOR:
            return redirect("supervisor-dashboard")


    student_profile = StudentProfile.objects.filter(user=request.user).first()
    placement = Placement.objects.filter(student=request.user).first()
    certificate = Certificate.objects.filter(student=request.user).first()
    evaluations_qs = SupervisorEvaluation.objects.filter(placement__student=request.user)
    uas_evaluation = evaluations_qs.filter(kind="UAS").order_by("-submitted_at").first()
    uas_evaluation = evaluations_qs.filter(kind="UTS").first()
    progress_reports_qs = request.user.progress_reports.order_by("-month")
    documents_form = None
    if student_profile:
        if request.method == "POST":
            documents_form = StudentDocumentUploadForm(
                request.POST, request.FILES, instance=student_profile
            )
            if documents_form.is_valid():
                documents_form.save()
                messages.success(request, "Dokumen berhasil diperbarui.")
                return redirect("student-dashboard")
            else:
                messages.error(request, "Perbaiki kesalahan pada formulir dokumen.")
        else:
            documents_form = StudentDocumentUploadForm(instance=student_profile)

    profile_complete = student_profile.has_required_documents() if student_profile else False
    missing_docs = student_profile.missing_documents() if student_profile else ["Profil mahasiswa"]
    placement_exists = placement is not None

    today = timezone.now().date()
    current_month = today.replace(day=1)
    current_report = progress_reports_qs.filter(month=current_month).first()
    application_due_date = date(2025, 10, 20)
    days_left = (application_due_date - today).days

    if days_left >= 0:
        deadline_state = "remaining"
        deadline_copy = f"{days_left} hari tersisa" if days_left else "Deadline hari ini"
    else:
        overdue = abs(days_left)
        deadline_state = "overdue"
        deadline_copy = f"Terlambat {overdue} hari"

    status_rows = []

    status_rows.append(
        {
            "label": "Profile Completion",
            "status_label": "Completed" if profile_complete else "Pending",
            "status_class": "done" if profile_complete else "pending",
            "details": "Dokumen wajib: CV, konsultasi, SPTJM",
            "extra": "Kurang: " + ", ".join(missing_docs) if not profile_complete else "",
            "updated_at": student_profile.updated_at if student_profile else None,
            "action_type": "anchor",
            "action_url": "#documents",
            "action_label": "Kelola dokumen",
        }
    )

    status_rows.append(
        {
            "label": "Internship Confirmation",
            "status_label": "Completed" if placement_exists else "Pending",
            "status_class": "done" if placement_exists else "pending",
            "details": "Form deklarasi posisi magang",
            "extra": placement.company if placement_exists else "Belum ada data perusahaan",
            "updated_at": placement.updated_at if placement_exists else None,
            "action_type": "named_url",
            "action_url": "student-placement",
            "action_label": "Isi form magang",
        }
    )

    status_rows.append(
        {
            "label": "Monthly Reports",
            "status_label": "Completed" if current_report else "Pending",
            "status_class": "done" if current_report else "pending",
            "details": "Laporan bulanan wajib",
            "extra": ("Laporan bulan " + current_report.month.strftime("%b %Y")) if current_report else ("Belum ada laporan untuk " + today.strftime("%b %Y")),
            "updated_at": current_report.updated_at if current_report else None,
            "action_type": "named_url",
            "action_url": "report-new",
            "action_label": "Isi laporan",
        }
    )

    status_rows.append(
        {
            "label": "Supervisor Report",
            "status_label": "Completed" if uas_evaluation and uas_evaluation.submitted_at else "Pending",
            "status_class": "done" if uas_evaluation and uas_evaluation.submitted_at else "pending",
            "details": "Status evaluasi UAS oleh supervisor",
            "extra": uas_evaluation.submitted_at.strftime("%d %b %Y") if uas_evaluation and uas_evaluation.submitted_at else "Supervisor belum mengirim",
            "updated_at": uas_evaluation.submitted_at if uas_evaluation else None,
            "action_type": None,
            "action_url": None,
            "action_label": None,
        }
    )

    quick_actions = []
    for row in status_rows:
        if row.get("action_label"):
            quick_actions.append({
                "title": row["label"],
                "cta": row["action_label"],
                "description": row["details"],
                "action_type": row["action_type"],
                "action_url": row["action_url"],
                "status_class": row["status_class"],
            })


    student_identity = {
        "name": request.user.get_full_name() or request.user.username,
        "nim": getattr(student_profile, "nim", "-"),
        "program": getattr(student_profile, "program_studi", "-"),
        "angkatan": getattr(student_profile, "angkatan", "-"),
    }

    job_seed = [
        {
            "id": "JOB-001",
            "title": "Software Engineer",
            "company": "PT Lorem Ipsum",
            "location": "Jakarta, Indonesia",
            "type": "Full-time",
            "level": "Mid",
            "salary": {"min": 12000000, "max": 18000000, "currency": "IDR", "period": "month"},
            "tags": ["JavaScript", "Node.js", "REST"],
            "summary": "Build and maintain backend services for a growing SaaS product.",
            "responsibilities": [
                "Implement APIs",
                "Write unit tests",
                "Review PRs",
                "Collaborate with frontend",
            ],
            "requirements": [
                "2+ years experience",
                "Node.js/Express",
                "SQL basics",
                "Git workflow",
            ],
            "postedAt": "2025-10-03",
            "applyUrl": "https://example.com/apply/JOB-001",
        },
        {
            "id": "JOB-002",
            "title": "Frontend Developer",
            "company": "PixelPanda Studio",
            "location": "Bandung, Indonesia (Hybrid)",
            "type": "Contract",
            "level": "Junior-Mid",
            "salary": {"min": 10000000, "max": 16000000, "currency": "IDR", "period": "month"},
            "tags": ["React", "TypeScript", "CSS"],
            "summary": "Ship responsive web UIs for client projects using React.",
            "responsibilities": [
                "Build components",
                "Hook up APIs",
                "Fix UI bugs",
                "Optimize performance",
            ],
            "requirements": [
                "React/TS",
                "CSS/Bootstrap/Tailwind",
                "API integration",
                "Basic testing",
            ],
            "postedAt": "2025-10-02",
            "applyUrl": "https://example.com/apply/JOB-002",
        },
        {
            "id": "JOB-003",
            "title": "Backend Developer",
            "company": "CloudNasi",
            "location": "Remote (Indonesia)",
            "type": "Full-time",
            "level": "Mid-Senior",
            "salary": {"min": 14000000, "max": 22000000, "currency": "IDR", "period": "month"},
            "tags": ["Go", "PostgreSQL", "Microservices"],
            "summary": "Design scalable services and data models for a cloud platform.",
            "responsibilities": [
                "Design schemas",
                "Own services",
                "CI/CD pipelines",
                "Monitoring & alerts",
            ],
            "requirements": [
                "Go or Java",
                "SQL & migrations",
                "Docker basics",
                "Cloud experience a plus",
            ],
            "postedAt": "2025-10-01",
            "applyUrl": "https://example.com/apply/JOB-003",
        },
    ]

    job_cards = []
    for job in job_seed:
        salary = job["salary"]
        salary_range = f"{salary['currency']} {salary['min']:,.0f} - {salary['max']:,.0f} per {salary['period']}"
        job_cards.append({
            "id": job["id"],
            "title": job["title"],
            "company": job["company"],
            "location": job["location"],
            "type": job["type"],
            "level": job["level"],
            "salary_range": salary_range.replace(",", "."),
            "tags": job["tags"],
            "summary": job["summary"],
            "responsibilities": job["responsibilities"],
            "requirements": job["requirements"],
            "apply_url": job["applyUrl"],
            "posted_at": date.fromisoformat(job["postedAt"]),
        })

    context = {
        "student_identity": student_identity,
        "student_profile": student_profile,
        "documents_form": documents_form,
        "profile_complete": profile_complete,
        "missing_docs": missing_docs,
        "placement": placement,
        "status_rows": status_rows,
        "quick_actions": quick_actions,
        "certificate": certificate,
        "application_due_date": application_due_date,
        "deadline_state": deadline_state,
        "deadline_copy": deadline_copy,
        "days_left": days_left,
        "job_cards": job_cards,
    }
    return render(request, "website/dashboard.html", context)


@login_required
def admin_dashboard(request):
    user_profile = getattr(request.user, "profile", None)
    if not user_profile or user_profile.role != Profile.ROLE_ADMIN:
        return HttpResponseForbidden("You do not have access to the admin dashboard.")

    students = StudentProfile.objects.select_related("user").order_by("user__username")
    placements = Placement.objects.select_related("student")
    placement_map = {placement.student_id: placement for placement in placements}
    certificates = Certificate.objects.select_related("student")
    certificate_map = {cert.student_id: cert for cert in certificates}

    pending_eval_qs = SupervisorEvaluation.objects.filter(submitted_at__isnull=True).select_related(
        "placement__student"
    )
    pending_eval_placement_ids = set(pending_eval_qs.values_list("placement_id", flat=True))

    total_students = students.count()
    total_confirmed = placements.count()
    pending_confirmation = max(total_students - total_confirmed, 0)
    awaiting_evaluation = len(pending_eval_placement_ids)
    total_completed = certificates.count()

    student_rows = []
    for profile in students:
        user = profile.user
        placement = placement_map.get(user.id)
        certificate = certificate_map.get(user.id)

        if certificate:
            status_label, status_class = "Completed", "status-completed"
        elif placement:
            if placement.id in pending_eval_placement_ids:
                status_label, status_class = "Awaiting evaluation", "status-awaiting"
            else:
                status_label, status_class = "Internship confirmed", "status-confirmed"
        else:
            status_label, status_class = "Awaiting confirmation", "status-pending"

        student_rows.append(
            {
                "profile": profile,
                "placement": placement,
                "status_label": status_label,
                "status_class": status_class,
                "has_certificate": bool(certificate),
            }
        )

    incomplete_certificates = [row for row in student_rows if row["placement"] and not row["has_certificate"]]

    context = {
        "metrics": {
            "registered": total_students,
            "confirmed": total_confirmed,
            "pending_confirmation": pending_confirmation,
            "awaiting_evaluation": awaiting_evaluation,
            "completed": total_completed,
        },
        "student_rows": student_rows,
        "incomplete_certificates": incomplete_certificates,
    }
    return render(request, "website/admin_dashboard.html", context)


@login_required
def registration_view(request):
    return HttpResponse("Registration placeholder")


def registration_public(request):
    """Step 1: collect email and password. Save to session and proceed to details."""
    if request.method == "POST":
        form = RegistrationStep1Form(request.POST)
        if form.is_valid():
            request.session["reg_email"] = form.cleaned_data["email"]
            request.session["reg_password"] = form.cleaned_data["password1"]
            return redirect("register-details")
    else:
        form = RegistrationStep1Form()
    return render(request, "auth/register.html", {"form": form})


def registration_details(request):
    """Step 2: collect student details and create the User + StudentProfile."""
    email = request.session.get("reg_email")
    password = request.session.get("reg_password")
    if not email or not password:
        return redirect("register")

    if request.method == "POST":
        form = RegistrationStep2Form(request.POST)
        if form.is_valid():
            user = User.objects.create_user(username=email, email=email, password=password)
            if hasattr(user, "profile"):
                user.profile.role = Profile.ROLE_STUDENT
                user.profile.save()
            StudentProfile.objects.create(
                user=user,
                nim=form.cleaned_data["nim"],
                program_studi=form.cleaned_data["program_studi"],
                angkatan=form.cleaned_data["angkatan"],
                wa=form.cleaned_data.get("wa", ""),
                outlook_email=email,
            )
            request.session.pop("reg_email", None)
            request.session.pop("reg_password", None)
            messages.success(request, "Registration complete. You can now log in.")
            return redirect("login")
    else:
        form = RegistrationStep2Form()
    return render(request, "auth/register_details.html", {"form": form, "email": email})


@login_required
def placement_view(request):
    student_profile = StudentProfile.objects.filter(user=request.user).first()
    if not student_profile:
        messages.error(request, "Profil mahasiswa tidak ditemukan.")
        return redirect("student-dashboard")

    if not student_profile.has_required_documents():
        messages.warning(request, "Lengkapi dokumen profil sebelum mengisi form magang.")
        return redirect("student-dashboard")

    placement = Placement.objects.filter(student=request.user).first()

    if request.method == "POST":
        form = PlacementForm(request.POST, request.FILES, instance=placement)
        if form.is_valid():
            placement_obj = form.save(commit=False)
            placement_obj.student = request.user
            placement_obj.save()
            messages.success(request, "Informasi magang berhasil disimpan.")
            return redirect("student-dashboard")
    else:
        form = PlacementForm(instance=placement)

    context = {
        "form": form,
        "placement": placement,
        "student_profile": student_profile,
    }
    return render(request, "website/placement_form.html", context)


@login_required
def supervisor_root(request):
    profile = getattr(request.user, "profile", None)
    if profile and profile.role == Profile.ROLE_SUPERVISOR:
        return redirect("supervisor-dashboard")
    return redirect("student-dashboard")


@login_required
def supervisor_dashboard(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != Profile.ROLE_SUPERVISOR:
        return redirect("student-dashboard")

    placement = (
        Placement.objects.filter(
            Q(supervisor_email__iexact=request.user.email)
            | Q(supervisor_email__iexact=request.user.username)
        )
        .select_related("student")
        .first()
    )

    student_profile = None
    reports = ProgressReport.objects.none()
    evaluation = None
    assignments = []

    quick_actions = []

    if placement:
        student_profile = StudentProfile.objects.filter(user=placement.student).first()
        reports = ProgressReport.objects.filter(student=placement.student).order_by("-month")
        evaluation = (
            SupervisorEvaluation.objects.filter(placement=placement, kind="UAS")
            .order_by("-created_at")
            .first()
        )

        evaluation_status = "Belum dijadwalkan"
        evaluation_disabled = True
        if evaluation:
            if evaluation.submitted_at:
                evaluation_status = f"Evaluasi dikirim {evaluation.submitted_at:%d %b %Y}"
            else:
                evaluation_status = "Menunggu pengisian"
                evaluation_disabled = False
        report_status = "Belum ada laporan"
        latest_report = reports.first()
        if latest_report:
            report_status = f"Laporan terakhir {latest_report.month:%b %Y}"
        assignments.append(
            {
                "student_name": placement.student.get_full_name() or placement.student.username,
                "period": f"{placement.start_date:%d %b %Y} - {placement.end_date:%d %b %Y}",
                "position": placement.position,
                "company": placement.company,
                "report_status": report_status,
                "evaluation_status": evaluation_status,
                "reports_url": reverse("supervisor-reports"),
                "evaluations_url": reverse("supervisor-evaluation-form"),
                "evaluation_disabled": evaluation_disabled,
            }
        )
    else:
        quick_actions = []

    quick_actions.append(
        {
            "title": "Isi evaluasi",
            "description": "Kirim penilaian UAS untuk mahasiswa",
            "url": reverse("supervisor-evaluation-form"),
            "disabled": not placement or not evaluation or (evaluation and evaluation.submitted_at),
        }
    )
    quick_actions.append(
        {
            "title": "Lihat laporan bulanan",
            "description": "Tinjau perkembangan mahasiswa per bulan",
            "url": reverse("supervisor-reports"),
            "disabled": not reports.exists(),
        }
    )

    context = {
        "student_profile": student_profile,
        "placement": placement,
        "reports": reports,
        "quick_actions": quick_actions,
        "assignments": assignments,
    }
    return render(request, "website/supervisor_dashboard.html", context)


@login_required
def supervisor_reports(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != Profile.ROLE_SUPERVISOR:
        return redirect("student-dashboard")

    placement = Placement.objects.filter(
        Q(supervisor_email__iexact=request.user.email)
        | Q(supervisor_email__iexact=request.user.username)
    ).select_related("student").first()

    if not placement:
        messages.warning(request, "Anda belum memiliki mahasiswa bimbingan.")
        return redirect("supervisor-dashboard")

    reports = ProgressReport.objects.filter(student=placement.student).order_by("-month")
    student_profile = StudentProfile.objects.filter(user=placement.student).first()

    context = {
        "placement": placement,
        "reports": reports,
        "student_profile": student_profile,
    }
    return render(request, "website/supervisor_reports.html", context)


@login_required
def supervisor_evaluation_form(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != Profile.ROLE_SUPERVISOR:
        return redirect("student-dashboard")

    placement = (
        Placement.objects.filter(
            Q(supervisor_email__iexact=request.user.email)
            | Q(supervisor_email__iexact=request.user.username)
        )
        .select_related("student")
        .first()
    )

    if not placement:
        messages.warning(request, "Anda belum memiliki mahasiswa bimbingan.")
        return redirect("supervisor-dashboard")

    evaluation = SupervisorEvaluation.objects.filter(placement=placement, kind="UAS").first()
    if not evaluation:
        messages.warning(request, "Form evaluasi belum tersedia.")
        return redirect("supervisor-dashboard")

    initial_data = evaluation.data or {}
    form = SupervisorEvaluationForm(initial=initial_data)

    if request.method == "POST":
        form = SupervisorEvaluationForm(request.POST)
        if form.is_valid():
            evaluation.data = form.cleaned_data
            evaluation.submitted_at = timezone.now()
            evaluation.save()
            messages.success(request, "Evaluasi berhasil dikirim.")
            return redirect("supervisor-dashboard")

    student_profile = StudentProfile.objects.filter(user=placement.student).first()

    rating_rows = []
    rating_choices = []
    if form.fields:
        rating_choices = form.fields[form.rating_fields[0][0]].choices
    for field_name, label in form.rating_fields:
        bound_field = form[field_name]
        rating_rows.append({
            "name": field_name,
            "label": label,
            "selected": bound_field.value(),
        })

    context = {
        "form": form,
        "placement": placement,
        "student_profile": student_profile,
        "evaluation": evaluation,
        "rating_rows": rating_rows,
        "rating_choices": rating_choices,
    }
    return render(request, "website/supervisor_evaluation_form.html", context)


@login_required
def supervisor_evaluations(request):
    profile = getattr(request.user, "profile", None)
    if not profile or profile.role != Profile.ROLE_SUPERVISOR:
        return redirect("student-dashboard")

    placement = Placement.objects.filter(
        Q(supervisor_email__iexact=request.user.email)
        | Q(supervisor_email__iexact=request.user.username)
    ).select_related("student").first()

    if not placement:
        messages.warning(request, "Anda belum memiliki mahasiswa bimbingan.")
        return redirect("supervisor-dashboard")

    evaluations = SupervisorEvaluation.objects.filter(placement=placement).order_by("kind")
    student_profile = StudentProfile.objects.filter(user=placement.student).first()

    context = {
        "placement": placement,
        "evaluations": evaluations,
        "student_profile": student_profile,
    }
    return render(request, "website/supervisor_evaluations.html", context)


@login_required
def report_new(request):
    student_profile = StudentProfile.objects.filter(user=request.user).first()
    if not student_profile:
        messages.error(request, "Profil mahasiswa tidak ditemukan.")
        return redirect("student-dashboard")

    initial_month = timezone.now().date().replace(day=1)
    report = ProgressReport.objects.filter(student=request.user, month=initial_month).first()

    if request.method == "POST":
        form = ProgressReportForm(request.POST, instance=report)
        if form.is_valid():
            progress = form.save(commit=False)
            progress.student = request.user
            progress.save()
            messages.success(request, "Laporan kemajuan berhasil disimpan.")
            return redirect("student-dashboard")
    else:
        form = ProgressReportForm(instance=report, initial={"month": initial_month})

    context = {
        "form": form,
        "student_profile": student_profile,
    }
    return render(request, "website/report_form.html", context)


def jobs_list(request):
    return HttpResponse("Jobs list placeholder")


@login_required
def my_applications(request):
    return HttpResponse("My applications placeholder")


@login_required
def certificate_view(request):
    return HttpResponse("Certificate placeholder")




















@login_required
def admin_student_detail(request, user_id):
    user_profile = getattr(request.user, "profile", None)
    if not user_profile or user_profile.role != Profile.ROLE_ADMIN:
        return HttpResponseForbidden("You do not have access to this page.")

    student = get_object_or_404(User, pk=user_id)
    student_profile = StudentProfile.objects.select_related("user").filter(user=student).first()
    base_profile = getattr(student, "profile", None)
    placement = Placement.objects.select_related("student").filter(student=student).first()
    certificate = Certificate.objects.filter(student=student).first()

    progress_reports_qs = ProgressReport.objects.filter(student=student).order_by("-month")
    evaluations_qs = SupervisorEvaluation.objects.filter(placement__student=student)
    uas_evaluation = evaluations_qs.filter(kind="UAS").order_by("-submitted_at").first()

    profile_complete = student_profile.has_required_documents() if student_profile else False
    missing_docs = student_profile.missing_documents() if student_profile else ["Profil mahasiswa"]
    placement_exists = placement is not None

    today = timezone.now().date()
    current_month = today.replace(day=1)
    current_report = progress_reports_qs.filter(month=current_month).first()
    application_due_date = date(2025, 10, 20)
    days_left = (application_due_date - today).days
    if days_left >= 0:
        deadline_state = "remaining"
        deadline_copy = f"{days_left} hari tersisa" if days_left else "Deadline hari ini"
    else:
        overdue = abs(days_left)
        deadline_state = "overdue"
        deadline_copy = f"Terlambat {overdue} hari"

    status_rows = []
    status_rows.append(
        {
            "label": "Profile Completion",
            "status_label": "Completed" if profile_complete else "Pending",
            "status_class": "status-completed" if profile_complete else "status-pending",
            "details": "Dokumen wajib: CV, konsultasi, SPTJM",
            "extra": "Kurang: " + ", ".join(missing_docs) if not profile_complete else "",
            "updated_at": student_profile.updated_at if student_profile else None,
        }
    )

    status_rows.append(
        {
            "label": "Internship Confirmation",
            "status_label": "Completed" if placement_exists else "Pending",
            "status_class": "status-confirmed" if placement_exists else "status-pending",
            "details": "Form deklarasi posisi magang",
            "extra": placement.company if placement_exists else "Belum ada data perusahaan",
            "updated_at": placement.updated_at if placement_exists else None,
        }
    )

    status_rows.append(
        {
            "label": "Monthly Reports",
            "status_label": "Completed" if current_report else "Pending",
            "status_class": "status-completed" if current_report else "status-awaiting",
            "details": "Laporan bulanan wajib",
            "extra": ("Laporan bulan " + current_report.month.strftime("%b %Y")) if current_report else ("Belum ada laporan untuk " + today.strftime("%b %Y")),
            "updated_at": current_report.updated_at if current_report else None,
        }
    )

    status_rows.append(
        {
            "label": "Supervisor Report",
            "status_label": "Completed" if uas_evaluation and uas_evaluation.submitted_at else "Pending",
            "status_class": "status-completed" if uas_evaluation and uas_evaluation.submitted_at else "status-awaiting",
            "details": "Status evaluasi UAS oleh supervisor",
            "extra": uas_evaluation.submitted_at.strftime("%d %b %Y") if uas_evaluation and uas_evaluation.submitted_at else "Supervisor belum mengirim",
            "updated_at": uas_evaluation.submitted_at if uas_evaluation else None,
        }
    )

    role_label = dict(Profile.ROLE_CHOICES).get(base_profile.role, base_profile.role) if base_profile else "Student"

    context = {
        "student": student,
        "student_profile": student_profile,
        "role_label": role_label,
        "placement": placement,
        "profile_complete": profile_complete,
        "missing_docs": missing_docs,
        "status_rows": status_rows,
        "progress_reports": progress_reports_qs,
        "certificate": certificate,
        "deadline_state": deadline_state,
        "deadline_copy": deadline_copy,
    }
    return render(request, "website/admin_student_detail.html", context)



