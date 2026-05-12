from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from .forms import EmployeeForm, TrainerForm, TrainingForm
from .models import Employee, Trainer

User = get_user_model()


class EmployeeFormTests(TestCase):
    def test_rejects_duplicate_username_on_create(self):
        User.objects.create_user(username="duplicate", password="secret123")
        form = EmployeeForm(
            data={
                "first_name": "Ali",
                "last_name": "Test",
                "username": "duplicate",
                "email": "ali@example.com",
                "phone": "0600000000",
                "password": "secret123",
                "department": "IT",
                "job_title": "Dev",
                "matricule": "EMP001",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)

    def test_allows_same_username_when_updating_same_employee(self):
        user = User.objects.create_user(username="employee1", password="secret123")
        employee = Employee.objects.create(user=user, department="IT", job_title="Dev", matricule="EMP002")
        form = EmployeeForm(
            instance=employee,
            data={
                "first_name": "Ali",
                "last_name": "Updated",
                "username": "employee1",
                "email": "ali.updated@example.com",
                "phone": "0600000001",
                "password": "",
                "department": "IT",
                "job_title": "Lead Dev",
                "matricule": "EMP002",
            },
        )

        self.assertTrue(form.is_valid(), form.errors)


class TrainerFormTests(TestCase):
    def test_rejects_duplicate_username_on_create(self):
        User.objects.create_user(username="duplicate", password="secret123")
        form = TrainerForm(
            data={
                "first_name": "Sara",
                "last_name": "Test",
                "username": "duplicate",
                "email": "sara@example.com",
                "phone": "0600000002",
                "password": "secret123",
                "specialty": "Python",
                "bio": "Bio",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)


class TrainingFormTests(TestCase):
    def test_rejects_end_date_before_start_date(self):
        form = TrainingForm(
            data={
                "title": "Django Basics",
                "description": "Intro",
                "objectives": "Learn Django",
                "start_date": date(2026, 5, 20),
                "end_date": date(2026, 5, 10),
                "max_participants": 10,
                "status": "PLANNED",
                "trainer": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("end_date", form.errors)

    def test_accepts_valid_date_range(self):
        form = TrainingForm(
            data={
                "title": "Django Basics",
                "description": "Intro",
                "objectives": "Learn Django",
                "start_date": date(2026, 5, 10),
                "end_date": date(2026, 5, 20),
                "max_participants": 10,
                "status": "PLANNED",
                "trainer": "",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
