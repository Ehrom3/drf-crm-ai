from django_filters import rest_framework as filters

from apps.crm.models import Grade, Review, Student, StudyGroup, Subject, Teacher


class SubjectFilter(filters.FilterSet):
    name = filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = Subject
        fields = ('name', 'code', 'is_active')


class TeacherFilter(filters.FilterSet):
    subject = filters.NumberFilter(method='filter_subject')
    min_rating = filters.NumberFilter(field_name='rating', lookup_expr='gte')
    min_experience = filters.NumberFilter(field_name='experience_years', lookup_expr='gte')
    max_hourly_rate = filters.NumberFilter(field_name='hourly_rate', lookup_expr='lte')
    is_active = filters.BooleanFilter(field_name='user__is_active')

    class Meta:
        model = Teacher
        fields = ('subject', 'min_rating', 'min_experience', 'max_hourly_rate', 'is_active')

    def filter_subject(self, queryset, name, value):
        return queryset.filter(subjects__id=value).distinct()


class StudentFilter(filters.FilterSet):
    group = filters.NumberFilter(method='filter_group')
    status = filters.ChoiceFilter(choices=Student.Status.choices)
    min_average_grade = filters.NumberFilter(field_name='average_grade', lookup_expr='gte')
    enrolled_after = filters.DateFilter(field_name='enrolled_at', lookup_expr='gte')
    enrolled_before = filters.DateFilter(field_name='enrolled_at', lookup_expr='lte')
    born_after = filters.DateFilter(field_name='date_of_birth', lookup_expr='gte')
    born_before = filters.DateFilter(field_name='date_of_birth', lookup_expr='lte')

    class Meta:
        model = Student
        fields = ('group', 'status', 'min_average_grade', 'enrolled_after', 'enrolled_before')

    def filter_group(self, queryset, name, value):
        return queryset.filter(groups__id=value).distinct()


class StudyGroupFilter(filters.FilterSet):
    student = filters.NumberFilter(method='filter_student')
    name = filters.CharFilter(lookup_expr='icontains')
    start_date_after = filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = filters.DateFilter(field_name='start_date', lookup_expr='lte')

    class Meta:
        model = StudyGroup
        fields = ('name', 'subject', 'teacher', 'student', 'start_date_after', 'start_date_before')

    def filter_student(self, queryset, name, value):
        return queryset.filter(students__id=value).distinct()


class GradeFilter(filters.FilterSet):
    value_min = filters.NumberFilter(field_name='value', lookup_expr='gte')
    value_max = filters.NumberFilter(field_name='value', lookup_expr='lte')
    graded_after = filters.DateTimeFilter(field_name='graded_at', lookup_expr='gte')
    graded_before = filters.DateTimeFilter(field_name='graded_at', lookup_expr='lte')

    class Meta:
        model = Grade
        fields = (
            'student', 'subject', 'teacher', 'grade_type',
            'value_min', 'value_max', 'graded_after', 'graded_before',
        )


class ReviewFilter(filters.FilterSet):
    score_min = filters.NumberFilter(field_name='score', lookup_expr='gte')
    score_max = filters.NumberFilter(field_name='score', lookup_expr='lte')
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')

    class Meta:
        model = Review
        fields = ('teacher', 'student', 'score', 'score_min', 'score_max', 'created_after', 'created_before')
