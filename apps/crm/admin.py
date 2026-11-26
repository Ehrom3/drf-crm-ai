from django.contrib import admin

from apps.crm.models import Grade, Review, Student, StudyGroup, Subject, Teacher


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'code')


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('user', 'experience_years', 'hourly_rate', 'created_at')
    list_filter = ('subjects',)
    search_fields = ('user__email', 'user__first_name', 'user__last_name')
    filter_horizontal = ('subjects',)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('user', 'status', 'enrolled_at', 'date_of_birth', 'parent_phone')
    list_filter = ('status', 'groups')
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'parent_phone')


@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'teacher', 'start_date', 'room')
    list_filter = ('subject', 'teacher')
    search_fields = ('name', 'room')
    filter_horizontal = ('students',)


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'teacher', 'value', 'grade_type', 'graded_at')
    list_filter = ('subject', 'teacher', 'grade_type', 'graded_at')
    search_fields = ('student__user__email', 'student__user__first_name', 'comment')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'student', 'score', 'created_at')
    list_filter = ('score', 'teacher')
    search_fields = ('teacher__user__email', 'student__user__email', 'comment')
