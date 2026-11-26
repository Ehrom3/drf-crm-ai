from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.users.models import Role


def is_admin(user):
    return user.is_authenticated and (user.is_superuser or user.role == Role.ADMIN)


def is_teacher(user):
    return user.is_authenticated and user.role == Role.TEACHER


def is_student(user):
    return user.is_authenticated and user.role == Role.STUDENT


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user)


class IsTeacherRole(BasePermission):
    def has_permission(self, request, view):
        return is_teacher(request.user)


class IsStudentRole(BasePermission):
    def has_permission(self, request, view):
        return is_student(request.user)


class IsAdminOrTeacherRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user) or is_teacher(request.user)


class IsAdminOrStudentRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user) or is_student(request.user)


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_admin(request.user)


class IsAdminOrTeacherOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or is_admin(request.user) or is_teacher(request.user)


class IsProfileOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if is_admin(request.user):
            return True
        owner = getattr(obj, 'user', None)
        return owner is not None and owner.pk == request.user.pk


class IsGroupTeacherOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return is_admin(request.user) or (
            request.user.is_authenticated and obj.teacher.user_id == request.user.pk
        )


class IsGradeTeacherOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return is_admin(request.user) or (
            request.user.is_authenticated and obj.teacher.user_id == request.user.pk
        )


class IsReviewAuthorOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return is_admin(request.user) or (
            request.user.is_authenticated and obj.student.user_id == request.user.pk
        )


class ActionPermissionMixin:
    action_permissions = {}

    def get_permissions(self):
        permission_classes = self.action_permissions.get(self.action, self.permission_classes)
        return [permission() for permission in permission_classes]
