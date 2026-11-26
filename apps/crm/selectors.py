from decimal import Decimal

from django.db.models import Avg, Count, DecimalField, Value
from django.db.models.functions import Coalesce

from apps.crm.models import Grade, Review, Student, StudyGroup, Teacher


def _zero(decimal_places):
    output_field = DecimalField(max_digits=5, decimal_places=decimal_places)
    return Value(Decimal('0'), output_field=output_field)


def teacher_queryset():
    rating_field = DecimalField(max_digits=3, decimal_places=2)
    return Teacher.objects.select_related('user').prefetch_related('subjects').annotate(
        rating=Coalesce(Avg('reviews__score'), _zero(2), output_field=rating_field),
        reviews_count=Count('reviews', distinct=True),
        students_count=Count('groups__students', distinct=True),
    )


def student_queryset():
    average_field = DecimalField(max_digits=5, decimal_places=2)
    return Student.objects.select_related('user').prefetch_related('groups__subject').annotate(
        average_grade=Coalesce(Avg('grades__value'), _zero(2), output_field=average_field),
        grades_count=Count('grades', distinct=True),
    )


def group_queryset():
    return StudyGroup.objects.select_related('subject', 'teacher__user').prefetch_related(
        'students__user'
    ).annotate(students_count=Count('students', distinct=True))


def grade_queryset():
    return Grade.objects.select_related('student__user', 'teacher__user', 'subject')


def review_queryset():
    return Review.objects.select_related('student__user', 'teacher__user')
