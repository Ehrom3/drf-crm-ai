from datetime import date

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.constants import OPTIONAL_PHONE_REGEX
from apps.core.models import TimeStampedModel


class Subject(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class Teacher(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='teacher_profile'
    )
    subjects = models.ManyToManyField(Subject, related_name='teachers', blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(60)])
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bio = models.TextField(blank=True)

    class Meta:
        ordering = ('user__last_name', 'user__first_name')

    def __str__(self):
        return self.user.full_name


class Student(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = 'active', _('Активный')
        GRADUATED = 'graduated', _('Выпускник')
        SUSPENDED = 'suspended', _('Приостановлен')

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_profile'
    )
    date_of_birth = models.DateField(null=True, blank=True)
    parent_phone = models.CharField(max_length=20, blank=True, validators=[RegexValidator(OPTIONAL_PHONE_REGEX)])
    enrolled_at = models.DateField(default=date.today)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ('user__last_name', 'user__first_name')

    def __str__(self):
        return self.user.full_name


class StudyGroup(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='groups')
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='groups')
    students = models.ManyToManyField(Student, related_name='groups', blank=True)
    start_date = models.DateField(default=date.today)
    room = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ('-start_date', 'name')

    def __str__(self):
        return self.name


class Grade(TimeStampedModel):
    class GradeType(models.TextChoices):
        HOMEWORK = 'homework', _('Домашняя работа')
        TEST = 'test', _('Тест')
        QUIZ = 'quiz', _('Опрос')
        EXAM = 'exam', _('Экзамен')
        PROJECT = 'project', _('Проект')

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='grades')
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name='grades')
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='grades')
    value = models.PositiveSmallIntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    grade_type = models.CharField(max_length=20, choices=GradeType.choices, default=GradeType.HOMEWORK, db_index=True)
    graded_at = models.DateTimeField(default=timezone.now, db_index=True)
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ('-graded_at',)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(value__gte=0, value__lte=100), name='grade_value_range'
            )
        ]

    def __str__(self):
        return f'{self.student} — {self.subject}: {self.value}'


class Review(TimeStampedModel):
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='reviews')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='reviews')
    score = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ('-created_at',)
        constraints = [
            models.UniqueConstraint(fields=('teacher', 'student'), name='unique_teacher_student_review'),
            models.CheckConstraint(condition=models.Q(score__gte=1, score__lte=5), name='review_score_range'),
        ]

    def __str__(self):
        return f'{self.student} — {self.teacher}: {self.score}'
