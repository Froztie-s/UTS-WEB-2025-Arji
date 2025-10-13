
from django import forms
from django.contrib.auth import get_user_model
from django.forms.widgets import ClearableFileInput

from .models import Placement, ProgressReport, StudentProfile

User = get_user_model()


class StyledClearableFileInput(ClearableFileInput):
    template_name = "widgets/styled_clearable_file_input.html"
    initial_text = "File saat ini"
    input_text = "Pilih file"
    clear_checkbox_label = "Hapus file"


class RegistrationStep1Form(forms.Form):
    # Render email as a plain text field so it picks up the same styles as other inputs
    email = forms.CharField(label="Email", max_length=254, widget=forms.TextInput)
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists")
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords don't match")
        return cleaned


class RegistrationStep2Form(forms.Form):
    nim = forms.CharField(label="NIM", max_length=20)
    program_studi = forms.CharField(label="Program Studi", max_length=100)
    # Render angkatan as a text input so it matches other styled inputs
    angkatan = forms.CharField(label="Angkatan", max_length=10)
    wa = forms.CharField(label="WhatsApp", max_length=30, required=False)

    def clean_nim(self):
        nim = self.cleaned_data["nim"].strip()
        if StudentProfile.objects.filter(nim=nim).exists():
            raise forms.ValidationError("This NIM is already registered")
        return nim


class StudentDocumentUploadForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "cv_file",
            "portfolio_file",
            "konsultasi_proof",
            "sptjm_file",
        ]
        labels = {
            "cv_file": "Curriculum Vitae",
            "portfolio_file": "Portfolio (opsional)",
            "konsultasi_proof": "Bukti konsultasi",
            "sptjm_file": "SPTJM",
        }
        widgets = {
            "cv_file": StyledClearableFileInput(attrs={"class": "file-input"}),
            "portfolio_file": StyledClearableFileInput(attrs={"class": "file-input"}),
            "konsultasi_proof": StyledClearableFileInput(attrs={"class": "file-input"}),
            "sptjm_file": StyledClearableFileInput(attrs={"class": "file-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["portfolio_file"].required = False


class PlacementForm(forms.ModelForm):
    class Meta:
        model = Placement
        fields = [
            "start_date",
            "end_date",
            "position",
            "company",
            "address",
            "business_field",
            "supervisor_name",
            "supervisor_email",
            "supervisor_wa",
            "acceptance_letter",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": "input"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "input"}),
            "address": forms.Textarea(attrs={"rows": 3, "class": "textarea"}),
        }
        labels = {
            "start_date": "Periode mulai",
            "end_date": "Periode selesai",
            "position": "Posisi",
            "company": "Nama perusahaan",
            "address": "Alamat perusahaan",
            "business_field": "Bidang usaha",
            "supervisor_name": "Nama supervisor",
            "supervisor_email": "Email supervisor",
            "supervisor_wa": "Kontak WA supervisor",
            "acceptance_letter": "Surat penerimaan magang",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["supervisor_wa"].required = False
        self.fields["acceptance_letter"].widget.attrs.setdefault("accept", ".pdf,.png,.jpg,.jpeg")
        for name, field in self.fields.items():
            if name not in {"start_date", "end_date", "address"}:
                field.widget.attrs.setdefault("class", "input")


class ProgressReportForm(forms.ModelForm):
    class Meta:
        model = ProgressReport
        fields = [
            "month",
            "company_profile",
            "jobdesk",
            "work_environment",
            "applied_lessons",
            "missing_lessons",
        ]
        widgets = {
            "month": forms.DateInput(attrs={"type": "date", "class": "input"}),
            "company_profile": forms.Textarea(attrs={"rows": 3, "class": "textarea"}),
            "jobdesk": forms.Textarea(attrs={"rows": 3, "class": "textarea"}),
            "work_environment": forms.Textarea(attrs={"rows": 3, "class": "textarea"}),
            "applied_lessons": forms.Textarea(attrs={"rows": 3, "class": "textarea"}),
            "missing_lessons": forms.Textarea(attrs={"rows": 3, "class": "textarea"}),
        }
        labels = {
            "month": "Periode laporan",
            "company_profile": "Profil perusahaan",
            "jobdesk": "Jobdesk",
            "work_environment": "Suasana lingkungan pekerjaan",
            "applied_lessons": "Pelajaran kuliah yang berguna",
            "missing_lessons": "Pengetahuan yang dibutuhkan tapi belum didapat",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["month"].widget.attrs.setdefault("min", "2025-01-01")


RATING_CHOICES = [(str(i), str(i)) for i in range(1, 6)]

class SupervisorEvaluationForm(forms.Form):
    rating_fields = [
        ("job_knowledge", "Job Knowledge"),
        ("quality_of_work", "Quality of Work"),
        ("productivity", "Productivity"),
        ("communication", "Communication"),
        ("teamwork", "Teamwork"),
        ("dependability", "Dependability"),
        ("initiative", "Initiative / Problem-Solving"),
        ("adaptability", "Adaptability"),
        ("leadership", "Leadership (if applicable)"),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, label in self.rating_fields:
            kwargs_field = {"label": label, "choices": RATING_CHOICES, "widget": forms.RadioSelect}
            if field_name == "leadership":
                kwargs_field["required"] = False
            self.fields[field_name] = forms.ChoiceField(**kwargs_field)

    feedback = forms.CharField(label="Feedback", widget=forms.Textarea(attrs={"rows": 3}), required=False)
    strengths = forms.CharField(label="Strengths", widget=forms.Textarea(attrs={"rows": 3}), required=False)
    improvement = forms.CharField(label="Areas for Improvement", widget=forms.Textarea(attrs={"rows": 3}), required=False)
    goals = forms.CharField(label="Goals", widget=forms.Textarea(attrs={"rows": 3}), required=False)

    def cleaned_json(self):
        return self.cleaned_data
