from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Attendance, Certificate, Employee, Enrollment, Evaluation, Trainer, Training, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Informations supplementaires", {"fields": ("role", "phone")}),
    )
    list_display = ("username", "first_name", "last_name", "role", "email", "is_staff")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "job_title", "matricule")
    search_fields = ("user__first_name", "user__last_name", "matricule", "department")


@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = ("user", "specialty")
    search_fields = ("user__first_name", "user__last_name", "specialty")


@admin.register(Training)
class TrainingAdmin(admin.ModelAdmin):
    list_display = ("title", "trainer", "start_date", "end_date", "status", "max_participants")
    list_filter = ("status", "start_date")
    search_fields = ("title",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("employee", "training", "status", "enrolled_at")
    list_filter = ("status",)


admin.site.register(Attendance)
admin.site.register(Evaluation)
admin.site.register(Certificate)
