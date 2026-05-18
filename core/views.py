from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import FileResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, ListView, RedirectView, TemplateView, UpdateView
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .forms import (
    EmployeeForm,
    EnrollmentStatusForm,
    EvaluationForm,
    TrainerForm,
    TrainingForm,
)
from .models import Attendance, Certificate, Employee, Enrollment, Notification, Trainer, Training, User


def ensure_certificate_for_enrollment(enrollment):
    return Certificate.objects.get_or_create(
        enrollment=enrollment,
        defaults={"reference": f"ATTEST-{enrollment.id:04d}-{timezone.now().year}"},
    )


def check_role(user, *roles):
    if not user.is_authenticated:
        return False
    return user.role in roles or user.is_superuser


class RoleRequiredMixin(LoginRequiredMixin):
    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        if not check_role(request.user, *self.allowed_roles):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class HomeRedirectView(LoginRequiredMixin, RedirectView):
    permanent = False

    def get_redirect_url(self, *args, **kwargs):
        if check_role(self.request.user, User.Roles.ADMIN):
            return reverse("dashboard")
        if check_role(self.request.user, User.Roles.TRAINER):
            return reverse("trainer_space")
        return reverse("employee_space")


class DashboardView(RoleRequiredMixin, TemplateView):
    template_name = "core/dashboard.html"
    allowed_roles = (User.Roles.ADMIN,)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["employee_count"] = Employee.objects.count()
        context["trainer_count"] = Trainer.objects.count()
        context["training_count"] = Training.objects.count()
        context["pending_enrollments"] = Enrollment.objects.filter(status=Enrollment.Status.PENDING).count()
        context["recent_trainings"] = Training.objects.select_related("trainer").order_by("-created_at")[:5]
        context["stats_by_status"] = Training.objects.values("status").annotate(total=Count("id"))
        return context


class EmployeeSpaceView(RoleRequiredMixin, TemplateView):
    template_name = "core/employee_space.html"
    allowed_roles = (User.Roles.EMPLOYEE,)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = self.request.user.employee_profile
        enrollments = profile.enrollments.select_related("training", "training__trainer__user")
        context["enrollments"] = enrollments
        context["available_trainings"] = Training.objects.select_related("trainer__user").exclude(
            enrollments__employee=profile
        )[:6]
        context["validated_count"] = enrollments.filter(status=Enrollment.Status.VALIDATED).count()
        context["pending_count"] = enrollments.filter(status=Enrollment.Status.PENDING).count()
        context["notifications"] = Notification.objects.filter(user=self.request.user)[:6]
        return context


class TrainerSpaceView(RoleRequiredMixin, TemplateView):
    template_name = "core/trainer_space.html"
    allowed_roles = (User.Roles.TRAINER,)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        trainer = self.request.user.trainer_profile
        trainings = trainer.trainings.all()
        enrollments = Enrollment.objects.filter(training__trainer=trainer).select_related("employee__user", "training")
        context["trainings"] = trainings
        context["enrollments"] = enrollments[:8]
        context["training_count"] = trainings.count()
        context["participant_count"] = enrollments.count()
        context["completed_count"] = trainings.filter(status=Training.Status.COMPLETED).count()
        return context


class EmployeeListView(RoleRequiredMixin, ListView):
    model = Employee
    template_name = "core/employee_list.html"
    context_object_name = "employees"
    allowed_roles = (User.Roles.ADMIN,)

    def get_queryset(self):
        return Employee.objects.select_related("user")


class EmployeeCreateView(RoleRequiredMixin, CreateView):
    template_name = "core/form.html"
    form_class = EmployeeForm
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("employee_list")

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Employe ajoute avec succes.")
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Ajouter un employe"
        return context


class EmployeeUpdateView(RoleRequiredMixin, UpdateView):
    model = Employee
    template_name = "core/form.html"
    form_class = EmployeeForm
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("employee_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = self.object
        return kwargs

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Employe modifie avec succes.")
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Modifier un employe"
        return context


class EmployeeDeleteView(RoleRequiredMixin, DeleteView):
    model = Employee
    template_name = "core/confirm_delete.html"
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("employee_list")

    def form_valid(self, form):
        self.object.user.delete()
        messages.success(self.request, "Employe supprime avec succes.")
        return HttpResponseRedirect(self.success_url)


class TrainerListView(RoleRequiredMixin, ListView):
    model = Trainer
    template_name = "core/trainer_list.html"
    context_object_name = "trainers"
    allowed_roles = (User.Roles.ADMIN,)

    def get_queryset(self):
        return Trainer.objects.select_related("user")


class TrainerCreateView(RoleRequiredMixin, CreateView):
    template_name = "core/form.html"
    form_class = TrainerForm
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("trainer_list")

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Formateur ajoute avec succes.")
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Ajouter un formateur"
        return context


class TrainerUpdateView(RoleRequiredMixin, UpdateView):
    model = Trainer
    template_name = "core/form.html"
    form_class = TrainerForm
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("trainer_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = self.object
        return kwargs

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Formateur modifie avec succes.")
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Modifier un formateur"
        return context


class TrainerDeleteView(RoleRequiredMixin, DeleteView):
    model = Trainer
    template_name = "core/confirm_delete.html"
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("trainer_list")

    def form_valid(self, form):
        self.object.user.delete()
        messages.success(self.request, "Formateur supprime avec succes.")
        return HttpResponseRedirect(self.success_url)


class TrainingListView(LoginRequiredMixin, ListView):
    model = Training
    template_name = "core/training_list.html"
    context_object_name = "trainings"

    def get_queryset(self):
        queryset = Training.objects.select_related("trainer__user")
        if check_role(self.request.user, User.Roles.TRAINER) and hasattr(self.request.user, "trainer_profile"):
            queryset = queryset.filter(trainer=self.request.user.trainer_profile)
        return queryset


class TrainingCreateView(RoleRequiredMixin, CreateView):
    template_name = "core/form.html"
    form_class = TrainingForm
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("training_list")

    def form_valid(self, form):
        training = form.save(commit=False)
        training.created_by = self.request.user
        training.save()
        messages.success(self.request, "Formation creee avec succes.")
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Creer une formation"
        return context


class TrainingUpdateView(RoleRequiredMixin, UpdateView):
    model = Training
    template_name = "core/form.html"
    form_class = TrainingForm
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("training_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Modifier une formation"
        return context


class TrainingDeleteView(RoleRequiredMixin, DeleteView):
    model = Training
    template_name = "core/confirm_delete.html"
    allowed_roles = (User.Roles.ADMIN,)
    success_url = reverse_lazy("training_list")


@login_required
def training_detail(request, pk):
    training = get_object_or_404(Training.objects.select_related("trainer__user"), pk=pk)
    enrollments = training.enrollments.select_related("employee__user", "evaluation").all()
    already_enrolled = False
    if hasattr(request.user, "employee_profile"):
        already_enrolled = enrollments.filter(employee=request.user.employee_profile).exists()
    return render(
        request,
        "core/training_detail.html",
        {
            "training": training,
            "enrollments": enrollments,
            "already_enrolled": already_enrolled,
        },
    )


@login_required
def enroll_training(request, pk):
    if not hasattr(request.user, "employee_profile"):
        raise PermissionDenied
    training = get_object_or_404(Training, pk=pk)
    if training.available_places <= 0:
        messages.error(request, "Aucune place disponible pour cette formation.")
        return redirect("training_detail", pk=pk)
    Enrollment.objects.get_or_create(employee=request.user.employee_profile, training=training)
    messages.success(request, "Inscription enregistree avec succes.")
    return redirect("my_trainings")


@login_required
def my_trainings(request):
    if hasattr(request.user, "employee_profile"):
        enrollments = request.user.employee_profile.enrollments.select_related("training", "training__trainer__user")
        notifications = Notification.objects.filter(user=request.user)[:8]
    elif hasattr(request.user, "trainer_profile"):
        enrollments = Enrollment.objects.filter(training__trainer=request.user.trainer_profile).select_related("employee__user", "training")
        notifications = []
    else:
        enrollments = Enrollment.objects.select_related("employee__user", "training")
        notifications = []
    return render(request, "core/my_trainings.html", {"enrollments": enrollments, "notifications": notifications})


@login_required
def manage_enrollments(request):
    if not check_role(request.user, User.Roles.ADMIN):
        raise PermissionDenied
    enrollments = Enrollment.objects.select_related("employee__user", "training")
    if request.method == "POST":
        enrollment = get_object_or_404(Enrollment, pk=request.POST.get("enrollment_id"))
        previous_status = enrollment.status
        form = EnrollmentStatusForm(request.POST, instance=enrollment)
        if form.is_valid():
            updated_enrollment = form.save()
            if previous_status != Enrollment.Status.APPROVED and updated_enrollment.status == Enrollment.Status.APPROVED:
                Notification.objects.create(
                    user=updated_enrollment.employee.user,
                    enrollment=updated_enrollment,
                    title="Inscription acceptee",
                    message=(
                        f"Votre inscription a la formation '{updated_enrollment.training.title}' "
                        "a ete acceptee par l'administration."
                    ),
                )
            if previous_status != Enrollment.Status.VALIDATED and updated_enrollment.status == Enrollment.Status.VALIDATED:
                ensure_certificate_for_enrollment(updated_enrollment)
            messages.success(request, "Statut de l'inscription mis a jour.")
            return redirect("manage_enrollments")
    return render(request, "core/enrollment_list.html", {"enrollments": enrollments, "status_choices": Enrollment.Status.choices})


@login_required
def mark_notification_read(request, notification_id):
    if request.method != "POST":
        raise PermissionDenied
    notification = get_object_or_404(Notification, pk=notification_id, user=request.user)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    messages.success(request, "Notification marquee comme lue.")
    return redirect(request.POST.get("next") or "employee_space")


@login_required
def mark_attendance(request, training_id):
    training = get_object_or_404(Training.objects.select_related("trainer__user"), pk=training_id)
    if not (check_role(request.user, User.Roles.ADMIN) or getattr(request.user, "trainer_profile", None) == training.trainer):
        raise PermissionDenied
    enrollments = training.enrollments.select_related("employee__user")
    session_date = timezone.localdate()
    if request.method == "POST":
        for enrollment in enrollments:
            present = request.POST.get(f"present_{enrollment.id}") == "on"
            previous_attendance = Attendance.objects.filter(
                enrollment=enrollment,
                session_date=session_date,
            ).first()
            Attendance.objects.update_or_create(
                enrollment=enrollment,
                session_date=session_date,
                defaults={"present": present, "marked_by": training.trainer},
            )
            was_absent_before = previous_attendance is not None and not previous_attendance.present
            if not present and not was_absent_before:
                Notification.objects.create(
                    user=enrollment.employee.user,
                    enrollment=enrollment,
                    title="Absence enregistree",
                    message=(
                        f"Vous avez ete marque absent pour la formation '{training.title}' "
                        f"le {session_date:%d/%m/%Y}."
                    ),
                )
        messages.success(request, "Presences enregistrees.")
        return redirect("training_detail", pk=training.id)
    present_ids = set(
        Attendance.objects.filter(enrollment__in=enrollments, session_date=session_date, present=True).values_list(
            "enrollment_id", flat=True
        )
    )
    return render(
        request,
        "core/attendance_form.html",
        {"training": training, "enrollments": enrollments, "session_date": session_date, "present_ids": present_ids},
    )


@login_required
def add_evaluation(request, enrollment_id):
    enrollment = get_object_or_404(Enrollment.objects.select_related("training__trainer", "employee__user"), pk=enrollment_id)
    trainer_profile = getattr(request.user, "trainer_profile", None)
    if not (check_role(request.user, User.Roles.ADMIN) or trainer_profile == enrollment.training.trainer):
        raise PermissionDenied
    if request.method == "POST":
        form = EvaluationForm(request.POST, instance=getattr(enrollment, "evaluation", None))
        if form.is_valid():
            evaluation = form.save(commit=False)
            evaluation.enrollment = enrollment
            evaluation.trainer = enrollment.training.trainer
            evaluation.save()
            if evaluation.score >= 10 and enrollment.status == Enrollment.Status.COMPLETED:
                enrollment.status = Enrollment.Status.VALIDATED
                enrollment.save(update_fields=["status"])
                ensure_certificate_for_enrollment(enrollment)
            messages.success(request, "Evaluation enregistree.")
            return redirect("training_detail", pk=enrollment.training_id)
    else:
        form = EvaluationForm(instance=getattr(enrollment, "evaluation", None))
    return render(request, "core/evaluation_form.html", {"form": form, "enrollment": enrollment})


@login_required
def certificate_list(request):
    if not hasattr(request.user, "employee_profile"):
        raise PermissionDenied
    enrollments = request.user.employee_profile.enrollments.select_related("training").filter(status=Enrollment.Status.VALIDATED)
    return render(request, "core/certificate_list.html", {"enrollments": enrollments})


@login_required
def download_certificate(request, enrollment_id):
    enrollment = get_object_or_404(
        Enrollment.objects.select_related("employee__user", "training"),
        pk=enrollment_id,
        employee=getattr(request.user, "employee_profile", None),
        status=Enrollment.Status.VALIDATED,
    )
    certificate, _ = ensure_certificate_for_enrollment(enrollment)

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle("Attestation de formation")
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawCentredString(300, 770, "Attestation de formation")
    pdf.setFont("Helvetica", 12)
    pdf.drawString(70, 700, f"Reference : {certificate.reference}")
    pdf.drawString(70, 670, "Nous attestons que :")
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(70, 640, enrollment.employee.user.get_full_name())
    pdf.setFont("Helvetica", 12)
    pdf.drawString(70, 610, f"a suivi avec succes la formation : {enrollment.training.title}")
    pdf.drawString(70, 580, f"Periode : du {enrollment.training.start_date} au {enrollment.training.end_date}")
    pdf.drawString(70, 550, f"Date de delivrance : {timezone.localdate()}")
    pdf.drawString(70, 500, "Signature de l'administration")
    pdf.line(70, 490, 220, 490)
    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"attestation_{certificate.reference}.pdf")
