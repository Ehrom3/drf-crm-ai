from rest_framework import status
from rest_framework.test import APITestCase

from apps.crm.models import Grade, Review, Student, StudyGroup, Subject, Teacher
from apps.users.models import Role, User


class CrmApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com', password='AdminPass123!',
            first_name='Admin', last_name='Adminov', phone='+79990000000',
        )
        self.teacher_user = User.objects.create_user(
            email='teacher@example.com', password='TeacherPass123!', role=Role.TEACHER,
            first_name='Ivan', last_name='Ivanov', phone='+79990000001',
        )
        self.teacher = Teacher.objects.create(user=self.teacher_user, experience_years=5)
        self.student_user = User.objects.create_user(
            email='student@example.com', password='StudentPass123!', role=Role.STUDENT,
            first_name='Maria', last_name='Petrova', phone='+79990000002',
        )
        self.student = Student.objects.create(user=self.student_user)
        self.second_student_user = User.objects.create_user(
            email='student2@example.com', password='StudentPass123!', role=Role.STUDENT,
            first_name='Petr', last_name='Petrov', phone='+79990000003',
        )
        self.second_student = Student.objects.create(user=self.second_student_user)
        self.subject = Subject.objects.create(name='Математика', code='MATH')
        self.teacher.subjects.add(self.subject)
        self.group = StudyGroup.objects.create(name='Математика 101', subject=self.subject, teacher=self.teacher)
        self.group.students.add(self.student)

    def test_subject_crud_and_permissions(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.post('/api/v1/subjects/', {'name': 'Физика', 'code': 'PHYS'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        response = self.client.post('/api/v1/subjects/', {'name': 'Физика', 'code': 'PHYS'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        subject_id = response.data['id']

        response = self.client.patch(f'/api/v1/subjects/{subject_id}/', {'is_active': False}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['is_active'])

        response = self.client.delete(f'/api/v1/subjects/{subject_id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_teacher_filtering_by_rating_and_subject(self):
        Review.objects.create(teacher=self.teacher, student=self.student, score=5)
        Review.objects.create(teacher=self.teacher, student=self.second_student, score=3)
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(f'/api/v1/teachers/?min_rating=4&subject={self.subject.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['rating'], '4.00')

        response = self.client.get('/api/v1/teachers/?min_rating=5')
        self.assertEqual(response.data['count'], 0)

    def test_teacher_can_update_own_profile_without_user_id(self):
        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.patch(f'/api/v1/teachers/{self.teacher.id}/', {'bio': 'Опытный преподаватель'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.bio, 'Опытный преподаватель')

    def test_students_are_scoped_for_student_role(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.get('/api/v1/students/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], self.student.id)

        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.get('/api/v1/students/')
        self.assertEqual(response.data['count'], 2)

    def test_student_can_update_only_own_profile(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.patch(f'/api/v1/students/{self.student.id}/', {'notes': 'Старательная'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.patch(f'/api/v1/students/{self.second_student.id}/', {'notes': 'Чужой'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_grade_creation_permissions_filters_and_visibility(self):
        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.post('/api/v1/grades/', {
            'student': self.student.id, 'subject': self.subject.id,
            'value': 95, 'grade_type': Grade.GradeType.TEST,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['teacher'], self.teacher.id)

        response = self.client.get('/api/v1/grades/?value_min=90')
        self.assertEqual(response.data['count'], 1)
        response = self.client.get('/api/v1/grades/?value_max=50')
        self.assertEqual(response.data['count'], 0)
        grade_id = self.client.get('/api/v1/grades/').data['results'][0]['id']

        self.client.force_authenticate(user=self.student_user)
        response = self.client.get('/api/v1/grades/')
        self.assertEqual(response.data['count'], 1)
        response = self.client.post('/api/v1/grades/', {
            'student': self.student.id, 'subject': self.subject.id, 'value': 5,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.delete(f'/api/v1/grades/{grade_id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_grade_requires_subject_assigned_to_teacher(self):
        other_subject = Subject.objects.create(name='История', code='HIST')
        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.post('/api/v1/grades/', {
            'student': self.student.id, 'subject': other_subject.id, 'value': 80,
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('subject', response.data)

    def test_review_flow_and_teacher_rating(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.post('/api/v1/reviews/', {
            'teacher': self.teacher.id, 'score': 5, 'comment': 'Отличный учитель',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        review_id = response.data['id']

        response = self.client.post('/api/v1/reviews/', {'teacher': self.teacher.id, 'score': 4}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.get(f'/api/v1/teachers/{self.teacher.id}/')
        self.assertEqual(response.data['rating'], '5.00')
        self.assertEqual(response.data['reviews_count'], 1)

        response = self.client.patch(f'/api/v1/reviews/{review_id}/', {'score': 4}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.patch(f'/api/v1/reviews/{review_id}/', {'score': 1}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(f'/api/v1/reviews/{review_id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_group_creation_by_teacher_assigns_teacher(self):
        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.post('/api/v1/groups/', {
            'name': 'Математика 102', 'subject_id': self.subject.id,
            'students': [self.student.id], 'room': '101',
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['teacher']['id'], self.teacher.id)
        self.assertEqual(response.data['students_count'], 1)

    def test_dashboard_permissions_and_metrics(self):
        Grade.objects.create(
            student=self.student, subject=self.subject, teacher=self.teacher, value=90,
        )
        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/v1/analytics/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_students'], 2)
        self.assertEqual(response.data['total_grades'], 1)
        self.assertEqual(len(response.data['top_teachers']), 1)

        self.client.force_authenticate(user=self.teacher_user)
        response = self.client.get('/api/v1/analytics/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_grades'], 1)

        self.client.force_authenticate(user=self.student_user)
        response = self.client.get('/api/v1/analytics/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
