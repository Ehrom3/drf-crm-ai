from decimal import Decimal

from django.db.models import Avg, Count, DecimalField, Value
from django.db.models.functions import Coalesce
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminOrTeacherRole
from apps.core.serializers import DashboardSerializer
from apps.crm.models import Grade, Review, Student, StudyGroup, Subject, Teacher
from apps.crm.serializers import GradeSerializer
from apps.users.models import Role, User


class DashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrTeacherRole]

    @extend_schema(responses=DashboardSerializer)
    def get(self, request):
        user = request.user
        is_teacher = user.role == Role.TEACHER
        scope = {'teacher__user': user} if is_teacher else {}

        teachers = Teacher.objects.filter(user=user) if is_teacher else Teacher.objects.all()
        students = Student.objects.filter(groups__teacher__user=user).distinct() if is_teacher else Student.objects.all()
        groups = StudyGroup.objects.filter(**scope) if is_teacher else StudyGroup.objects.all()
        grades = Grade.objects.filter(**scope) if is_teacher else Grade.objects.all()
        reviews = Review.objects.filter(**scope) if is_teacher else Review.objects.all()

        top_teachers = teachers.annotate(
            rating=Coalesce(
                Avg('reviews__score'),
                Value(Decimal('0'), output_field=DecimalField(max_digits=3, decimal_places=2)),
                output_field=DecimalField(max_digits=3, decimal_places=2),
            ),
            reviews_count=Count('reviews', distinct=True),
        ).order_by('-rating')[:5]

        average_grade = grades.aggregate(value=Avg('value'))['value'] or Decimal('0')
        data = {
            'total_users': User.objects.count() if not is_teacher else students.count() + 1,
            'total_teachers': teachers.count(),
            'total_students': students.count(),
            'total_subjects': Subject.objects.count(),
            'total_groups': groups.count(),
            'total_grades': grades.count(),
            'average_grade': average_grade,
            'top_teachers': [
                {
                    'id': teacher.id,
                    'full_name': teacher.user.full_name,
                    'rating': teacher.rating,
                    'reviews_count': teacher.reviews_count,
                }
                for teacher in top_teachers
            ],
            'recent_grades': GradeSerializer(
                grades.select_related('student__user', 'teacher__user', 'subject')[:5],
                many=True,
                context={'request': request},
            ).data,
        }
        return Response(data)
