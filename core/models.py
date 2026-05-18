from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Roles(models.TextChoices):
        ADMIN = "ADMIN", "Administrateur"
        TRAINER = "TRAINER", "Formateur"
        EMPLOYEE = "EMPLOYEE", "Employe"

    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.EMPLOYEE)
    phone = models.CharField(max_length=20, blank=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Roles.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name() or self.username} - {self.get_role_display()}"


class Employee(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employee_profile")
    department = models.CharField(max_length=150)
    job_title = models.CharField(max_length=150)
    matricule = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.matricule})"


class Trainer(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trainer_profile")
    specialty = models.CharField(max_length=150)
    bio = models.TextField(blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Training(models.Model):
    class Status(models.TextChoices):
        PLANNED = "PLANNED", "Planifiee"
        ONGOING = "ONGOING", "En cours"
        COMPLETED = "COMPLETED", "Terminee"

    title = models.CharField(max_length=200)
    description = models.TextField()
    objectives = models.TextField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    max_participants = models.PositiveIntegerField(default=20)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True, related_name="trainings")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_trainings")
    support_file = models.FileField(upload_to="supports/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_date", "title"]

    def __str__(self):
        return self.title

    @property
    def available_places(self):
        return self.max_participants - self.enrollments.count()


class Enrollment(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "En attente"
        APPROVED = "APPROVED", "Approuvee"
        COMPLETED = "COMPLETED", "Terminee"
        VALIDATED = "VALIDATED", "Validee"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="enrollments")
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("employee", "training")
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.employee} - {self.training}"


class Attendance(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="attendances")
    session_date = models.DateField(default=timezone.localdate)
    present = models.BooleanField(default=False)
    remarks = models.CharField(max_length=255, blank=True)
    marked_by = models.ForeignKey(
        Trainer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendances",
    )

    class Meta:
        unique_together = ("enrollment", "session_date")
        ordering = ["-session_date"]

    def __str__(self):
        return f"{self.enrollment} - {self.session_date}"


class Evaluation(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name="evaluation")
    trainer = models.ForeignKey(Trainer, on_delete=models.SET_NULL, null=True, blank=True, related_name="evaluations")
    score = models.DecimalField(max_digits=5, decimal_places=2)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Evaluation {self.enrollment}"


class Certificate(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name="certificate")
    reference = models.CharField(max_length=50, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.reference


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")
    title = models.CharField(max_length=150)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.title}"
