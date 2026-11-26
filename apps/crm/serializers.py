from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from apps.crm.models import Grade, Review, Student, StudyGroup, Subject, Teacher
from apps.users.models import Role, User
from apps.users.serializers import UserSerializer


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ('id', 'name', 'code', 'description', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')


class TeacherShortSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = Teacher
        fields = ('id', 'full_name')


class StudentShortSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = Student
        fields = ('id', 'full_name')


class TeacherListSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    subjects = SubjectSerializer(many=True, read_only=True)
    rating = serializers.DecimalField(max_digits=3, decimal_places=2, read_only=True)
    reviews_count = serializers.IntegerField(read_only=True)
    students_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Teacher
        fields = (
            'id', 'user', 'subjects', 'experience_years', 'hourly_rate', 'bio',
            'rating', 'reviews_count', 'students_count', 'created_at', 'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')


class TeacherWriteSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=Role.TEACHER), required=False
    )
    subject_ids = serializers.PrimaryKeyRelatedField(
        source='subjects', queryset=Subject.objects.all(), many=True, required=False, write_only=True
    )

    class Meta:
        model = Teacher
        fields = ('id', 'user', 'subject_ids', 'experience_years', 'hourly_rate', 'bio')
        read_only_fields = ('id',)

    def validate_user(self, value):
        if self.instance and self.instance.user_id == value.pk:
            return value
        if Teacher.objects.filter(user=value).exists():
            raise serializers.ValidationError('У этого пользователя уже есть профиль учителя.')
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        if (
            'user' not in attrs
            and request
            and request.user.is_authenticated
            and request.user.role == Role.TEACHER
        ):
            attrs['user'] = request.user
        if self.instance is None and 'user' not in attrs:
            raise serializers.ValidationError({'user': 'Укажите пользователя.'})
        return attrs


class StudentListSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    groups = serializers.SlugRelatedField(many=True, read_only=True, slug_field='name')
    average_grade = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    grades_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Student
        fields = (
            'id', 'user', 'date_of_birth', 'parent_phone', 'enrolled_at', 'status',
            'notes', 'groups', 'average_grade', 'grades_count', 'created_at', 'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')


class StudentWriteSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(role=Role.STUDENT))

    class Meta:
        model = Student
        fields = ('id', 'user', 'date_of_birth', 'parent_phone', 'enrolled_at', 'status', 'notes')
        read_only_fields = ('id',)

    def validate_user(self, value):
        if self.instance and self.instance.user_id == value.pk:
            return value
        if Student.objects.filter(user=value).exists():
            raise serializers.ValidationError('У этого пользователя уже есть профиль ученика.')
        return value


class StudentSelfUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ('id', 'date_of_birth', 'parent_phone', 'notes')
        read_only_fields = ('id',)


class StudyGroupSerializer(serializers.ModelSerializer):
    subject = SubjectSerializer(read_only=True)
    teacher = TeacherShortSerializer(read_only=True)
    subject_id = serializers.PrimaryKeyRelatedField(
        source='subject', queryset=Subject.objects.all(), write_only=True
    )
    teacher_id = serializers.PrimaryKeyRelatedField(
        source='teacher', queryset=Teacher.objects.all(), write_only=True, required=False
    )
    students = serializers.PrimaryKeyRelatedField(
        queryset=Student.objects.all(), many=True, required=False
    )
    student_details = StudentShortSerializer(source='students', many=True, read_only=True)
    students_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = StudyGroup
        fields = (
            'id', 'name', 'subject', 'subject_id', 'teacher', 'teacher_id',
            'students', 'student_details', 'students_count', 'start_date', 'room',
            'created_at', 'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')

    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.role == Role.TEACHER:
            attrs['teacher'] = request.user.teacher_profile
        if self.instance is None and 'teacher' not in attrs:
            raise serializers.ValidationError({'teacher_id': 'Укажите учителя.'})
        return attrs


class GradeSerializer(serializers.ModelSerializer):
    student_detail = StudentShortSerializer(source='student', read_only=True)
    teacher_detail = TeacherShortSerializer(source='teacher', read_only=True)
    subject_detail = SubjectSerializer(source='subject', read_only=True)
    student = serializers.PrimaryKeyRelatedField(queryset=Student.objects.all())
    subject = serializers.PrimaryKeyRelatedField(queryset=Subject.objects.all())
    teacher = serializers.PrimaryKeyRelatedField(queryset=Teacher.objects.all(), required=False)

    class Meta:
        model = Grade
        fields = (
            'id', 'student', 'student_detail', 'subject', 'subject_detail',
            'teacher', 'teacher_detail', 'value', 'grade_type', 'graded_at',
            'comment', 'created_at', 'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')

    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user.role == Role.TEACHER:
            attrs['teacher'] = request.user.teacher_profile
        teacher = attrs.get('teacher') or (self.instance.teacher if self.instance else None)
        subject = attrs.get('subject') or (self.instance.subject if self.instance else None)
        if teacher is None:
            raise serializers.ValidationError({'teacher': 'Укажите учителя.'})
        if teacher.subjects.exists() and not teacher.subjects.filter(pk=subject.pk).exists():
            raise serializers.ValidationError({'subject': 'Предмет не закреплён за этим учителем.'})
        return attrs


class ReviewSerializer(serializers.ModelSerializer):
    teacher_detail = TeacherShortSerializer(source='teacher', read_only=True)
    student_detail = StudentShortSerializer(source='student', read_only=True)
    teacher = serializers.PrimaryKeyRelatedField(queryset=Teacher.objects.all(), required=False)
    student = serializers.PrimaryKeyRelatedField(queryset=Student.objects.all(), required=False)

    class Meta:
        model = Review
        fields = (
            'id', 'teacher', 'teacher_detail', 'student', 'student_detail',
            'score', 'comment', 'created_at', 'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')
        validators = []

    def validate(self, attrs):
        request = self.context.get('request')
        student = attrs.get('student') or (self.instance.student if self.instance else None)
        if student is None and request and hasattr(request.user, 'student_profile'):
            student = request.user.student_profile
            attrs['student'] = student
        if student is None:
            raise serializers.ValidationError({'student': 'Укажите ученика.'})
        if request and request.user.role == Role.STUDENT and student.user_id != request.user.pk:
            raise PermissionDenied('Нельзя оставить отзыв от лица другого ученика.')
        teacher = attrs.get('teacher') or (self.instance.teacher if self.instance else None)
        if teacher is None:
            raise serializers.ValidationError({'teacher': 'Укажите учителя.'})
        if teacher.user_id == student.user_id:
            raise serializers.ValidationError('Нельзя оставить отзыв о самом себе.')
        if self.instance is None and Review.objects.filter(teacher=teacher, student=student).exists():
            raise serializers.ValidationError('Отзыв об этом учителе уже существует.')
        return attrs
