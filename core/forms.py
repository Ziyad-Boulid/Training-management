from django import forms
from django.contrib.auth import get_user_model

from .models import Employee, Enrollment, Evaluation, Trainer, Training

User = get_user_model()


class EmployeeForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20, required=False)
    password = forms.CharField(widget=forms.PasswordInput, required=False)

    class Meta:
        model = Employee
        fields = ["department", "job_title", "matricule"]

    def __init__(self, *args, **kwargs):
        self.profile_instance = kwargs.get("instance")
        super().__init__(*args, **kwargs)
        if self.profile_instance:
            user = self.profile_instance.user
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["username"].initial = user.username
            self.fields["email"].initial = user.email
            self.fields["phone"].initial = user.phone
            self.fields["password"].help_text = "Laissez vide pour conserver le mot de passe actuel."

    def clean_username(self):
        username = self.cleaned_data["username"]
        queryset = User.objects.filter(username=username)
        if self.profile_instance:
            queryset = queryset.exclude(pk=self.profile_instance.user_id)
        if queryset.exists():
            raise forms.ValidationError("Ce nom d'utilisateur existe deja.")
        return username

    def save(self, commit=True):
        employee = super().save(commit=False)
        if self.profile_instance:
            user = self.profile_instance.user
        else:
            user = User(role=User.Roles.EMPLOYEE)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.username = self.cleaned_data["username"]
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data["phone"]
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        elif not user.pk:
            user.set_password("ChangeMe123!")
        if commit:
            user.save()
            employee.user = user
            employee.save()
        return employee


class TrainerForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=20, required=False)
    password = forms.CharField(widget=forms.PasswordInput, required=False)

    class Meta:
        model = Trainer
        fields = ["specialty", "bio"]

    def __init__(self, *args, **kwargs):
        self.profile_instance = kwargs.get("instance")
        super().__init__(*args, **kwargs)
        if self.profile_instance:
            user = self.profile_instance.user
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["username"].initial = user.username
            self.fields["email"].initial = user.email
            self.fields["phone"].initial = user.phone
            self.fields["password"].help_text = "Laissez vide pour conserver le mot de passe actuel."

    def clean_username(self):
        username = self.cleaned_data["username"]
        queryset = User.objects.filter(username=username)
        if self.profile_instance:
            queryset = queryset.exclude(pk=self.profile_instance.user_id)
        if queryset.exists():
            raise forms.ValidationError("Ce nom d'utilisateur existe deja.")
        return username

    def save(self, commit=True):
        trainer = super().save(commit=False)
        if self.profile_instance:
            user = self.profile_instance.user
        else:
            user = User(role=User.Roles.TRAINER)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.username = self.cleaned_data["username"]
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data["phone"]
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        elif not user.pk:
            user.set_password("ChangeMe123!")
        if commit:
            user.save()
            trainer.user = user
            trainer.save()
        return trainer


class TrainingForm(forms.ModelForm):
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        if start_date and end_date and end_date < start_date:
            self.add_error("end_date", "La date de fin doit etre posterieure ou egale a la date de debut.")
        return cleaned_data

    class Meta:
        model = Training
        fields = [
            "title",
            "description",
            "objectives",
            "start_date",
            "end_date",
            "max_participants",
            "status",
            "trainer",
            "support_file",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "objectives": forms.Textarea(attrs={"rows": 3}),
        }


class EvaluationForm(forms.ModelForm):
    class Meta:
        model = Evaluation
        fields = ["score", "feedback"]
        widgets = {"feedback": forms.Textarea(attrs={"rows": 4})}


class EnrollmentStatusForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ["status"]
