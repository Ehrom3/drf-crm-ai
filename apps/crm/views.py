from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from apps.core.permissions import (
    ActionPermissionMixin,
    IsAdminOrReadOnly,
    IsAdminOrStudentRole,
    IsAdminOrTeacherRole,
    IsAdminRole,
    IsGradeTeacherOrAdmin,
    IsGroupTeacherOrAdmin,
    IsProfileOwnerOrAdmin,
    IsReviewAuthorOrAdmin,
    IsStudentRole,
)
from apps.crm.filters import (
    GradeFilter,
    ReviewFilter,
    StudentFilter,
    StudyGroupFilter,
    SubjectFilter,
    TeacherFilter,
)
from apps.crm.models import Subject
from apps.crm.selectors import (
    grade_queryset,
    group_queryset,
    review_queryset,
    student_queryset,
    teacher_queryset,
)
from apps.crm.serializers import (
    GradeSerializer,
    ReviewSerializer,
    StudentListSerializer,
    StudentSelfUpdateSerializer,
    StudentWriteSerializer,
    StudyGroupSerializer,
    SubjectSerializer,
    TeacherListSerializer,
    TeacherWriteSerializer,
)
from apps.users.models import Role


class SubjectViewSet(ActionPermissionMixin, viewsets.ModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    filterset_class = SubjectFilter
    search_fields = ('name', 'code', 'description')
    ordering_fields = ('name', 'code', 'created_at')
    ordering = ('name',)
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


class TeacherViewSet(ActionPermissionMixin, viewsets.ModelViewSet):
    serializer_class = TeacherListSerializer
    filterset_class = TeacherFilter
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'user__patronymic', 'bio')
    ordering_fields = ('user__last_name', 'experience_years', 'hourly_rate', 'rating', 'created_at')
    ordering = ('user__last_name',)
    permission_classes = [IsAuthenticated, IsAdminRole]
    action_permissions = {
        'list': [IsAuthenticated],
        'retrieve': [IsAuthenticated],
        'create': [IsAuthenticated, IsAdminRole],
        'update': [IsAuthenticated, IsProfileOwnerOrAdmin],
        'partial_update': [IsAuthenticated, IsProfileOwnerOrAdmin],
        'destroy': [IsAuthenticated, IsAdminRole],
    }

    def get_queryset(self):
        return teacher_queryset()

    def perform_create(self, serializer):
        serializer.save()
        serializer.instance = teacher_queryset().get(pk=serializer.instance.pk)

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return TeacherWriteSerializer
        return TeacherListSerializer


class StudentViewSet(ActionPermissionMixin, viewsets.ModelViewSet):
    serializer_class = StudentListSerializer
    filterset_class = StudentFilter
    search_fields = ('user__email', 'user__first_name', 'user__last_name', 'parent_phone', 'notes')
    ordering_fields = ('user__last_name', 'enrolled_at', 'average_grade', 'created_at')
    ordering = ('user__last_name',)
    permission_classes = [IsAuthenticated, IsAdminRole]
    action_permissions = {
        'list': [IsAuthenticated],
        'retrieve': [IsAuthenticated],
        'create': [IsAuthenticated, IsAdminRole],
        'update': [IsAuthenticated, IsProfileOwnerOrAdmin],
        'partial_update': [IsAuthenticated, IsProfileOwnerOrAdmin],
        'destroy': [IsAuthenticated, IsAdminRole],
    }

    def get_queryset(self):
        queryset = student_queryset()
        user = self.request.user
        if user.is_authenticated and user.role == Role.STUDENT:
            queryset = queryset.filter(user=user)
        return queryset

    def get_serializer_class(self):
        user = self.request.user
        if self.action in ('update', 'partial_update') and user.is_authenticated and user.role == Role.STUDENT:
            return StudentSelfUpdateSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return StudentWriteSerializer
        return StudentListSerializer

    def perform_create(self, serializer):
        serializer.save()
        serializer.instance = student_queryset().get(pk=serializer.instance.pk)


class StudyGroupViewSet(ActionPermissionMixin, viewsets.ModelViewSet):
    serializer_class = StudyGroupSerializer
    filterset_class = StudyGroupFilter
    search_fields = ('name', 'room', 'subject__name', 'teacher__user__email')
    ordering_fields = ('name', 'start_date', 'students_count', 'created_at')
    ordering = ('-start_date',)
    permission_classes = [IsAuthenticated, IsAdminOrTeacherRole]
    action_permissions = {
        'list': [IsAuthenticated],
        'retrieve': [IsAuthenticated],
        'create': [IsAuthenticated, IsAdminOrTeacherRole],
        'update': [IsAuthenticated, IsGroupTeacherOrAdmin],
        'partial_update': [IsAuthenticated, IsGroupTeacherOrAdmin],
        'destroy': [IsAuthenticated, IsAdminRole],
    }

    def get_queryset(self):
        return group_queryset()

    def perform_create(self, serializer):
        serializer.save()
        serializer.instance = group_queryset().get(pk=serializer.instance.pk)


class GradeViewSet(ActionPermissionMixin, viewsets.ModelViewSet):
    serializer_class = GradeSerializer
    filterset_class = GradeFilter
    search_fields = ('student__user__email', 'teacher__user__email', 'subject__name', 'comment')
    ordering_fields = ('graded_at', 'value', 'created_at')
    ordering = ('-graded_at',)
    permission_classes = [IsAuthenticated, IsAdminOrTeacherRole]
    action_permissions = {
        'list': [IsAuthenticated],
        'retrieve': [IsAuthenticated],
        'create': [IsAuthenticated, IsAdminOrTeacherRole],
        'update': [IsAuthenticated, IsGradeTeacherOrAdmin],
        'partial_update': [IsAuthenticated, IsGradeTeacherOrAdmin],
        'destroy': [IsAuthenticated, IsGradeTeacherOrAdmin],
    }

    def get_queryset(self):
        queryset = grade_queryset()
        user = self.request.user
        if user.is_authenticated:
            if user.role == Role.STUDENT:
                queryset = queryset.filter(student__user=user)
            elif user.role == Role.TEACHER:
                queryset = queryset.filter(teacher__user=user)
        return queryset


class ReviewViewSet(ActionPermissionMixin, viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    filterset_class = ReviewFilter
    search_fields = ('teacher__user__email', 'student__user__email', 'comment')
    ordering_fields = ('score', 'created_at')
    ordering = ('-created_at',)
    permission_classes = [IsAuthenticated, IsStudentRole]
    action_permissions = {
        'list': [IsAuthenticated],
        'retrieve': [IsAuthenticated],
        'create': [IsAuthenticated, IsAdminOrStudentRole],
        'update': [IsAuthenticated, IsReviewAuthorOrAdmin],
        'partial_update': [IsAuthenticated, IsReviewAuthorOrAdmin],
        'destroy': [IsAuthenticated, IsReviewAuthorOrAdmin],
    }

    def get_queryset(self):
        return review_queryset()
