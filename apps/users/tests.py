from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.test import APITestCase

from apps.crm.models import Student, Teacher
from apps.users.models import Role, User


class AuthApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com', password='AdminPass123!',
            first_name='Admin', last_name='Adminov', phone='+79990000000',
        )
        self.teacher_user = User.objects.create_user(
            email='teacher@example.com', password='TeacherPass123!', role=Role.TEACHER,
            first_name='Ivan', last_name='Ivanov', phone='+79990000001',
        )
        self.student_user = User.objects.create_user(
            email='student@example.com', password='StudentPass123!', role=Role.STUDENT,
            first_name='Maria', last_name='Petrova', phone='+79990000002',
        )

    def test_register_student_creates_user_and_profile(self):
        response = self.client.post('/api/v1/auth/register/', {
            'email': 'new.student@example.com',
            'password': 'StrongPass123!',
            'password_repeat': 'StrongPass123!',
            'first_name': 'Anna',
            'last_name': 'Smirnova',
            'phone': '+79991112233',
            'role': Role.STUDENT,
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='new.student@example.com')
        self.assertTrue(user.check_password('StrongPass123!'))
        self.assertTrue(Student.objects.filter(user=user).exists())

    def test_register_teacher_creates_profile(self):
        response = self.client.post('/api/v1/auth/register/', {
            'email': 'new.teacher@example.com',
            'password': 'StrongPass123!',
            'password_repeat': 'StrongPass123!',
            'first_name': 'Oleg',
            'last_name': 'Smirnov',
            'phone': '+79994445566',
            'role': Role.TEACHER,
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email='new.teacher@example.com')
        self.assertTrue(Teacher.objects.filter(user=user).exists())

    def test_register_rejects_admin_role_and_mismatched_password(self):
        payload = {
            'email': 'new.admin@example.com',
            'password': 'StrongPass123!',
            'password_repeat': 'StrongPass123!',
            'first_name': 'Admin',
            'last_name': 'New',
            'phone': '+79993334455',
            'role': Role.ADMIN,
        }
        self.assertEqual(self.client.post('/api/v1/auth/register/', payload, format='json').status_code, 400)
        payload['role'] = Role.STUDENT
        payload['password_repeat'] = 'OtherPass123!'
        self.assertEqual(self.client.post('/api/v1/auth/register/', payload, format='json').status_code, 400)

    def test_login_returns_tokens_and_user(self):
        response = self.client.post('/api/v1/auth/token/', {
            'email': 'student@example.com', 'password': 'StudentPass123!',
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['role'], Role.STUDENT)

    def test_me_retrieve_and_update(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get('/api/v1/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], self.student_user.email)

        response = self.client.patch('/api/v1/auth/me/', {'first_name': 'MariaUpdated'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.student_user.refresh_from_db()
        self.assertEqual(self.student_user.first_name, 'MariaUpdated')

    def test_change_password(self):
        self.client.force_authenticate(user=self.student_user)
        response = self.client.post('/api/v1/auth/change-password/', {
            'old_password': 'StudentPass123!',
            'new_password': 'NewStudentPass123!',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=None)
        self.assertIsNotNone(authenticate(email='student@example.com', password='NewStudentPass123!'))

    def test_users_endpoint_admin_only(self):
        self.client.force_authenticate(user=self.student_user)
        self.assertEqual(self.client.get('/api/v1/users/').status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/v1/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 3)

        response = self.client.post('/api/v1/users/', {
            'email': 'created@example.com',
            'password': 'CreatedPass123!',
            'first_name': 'New',
            'last_name': 'User',
            'role': Role.TEACHER,
            'phone': '+79995556677',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='created@example.com').exists())

    def test_pagination(self):
        for index in range(25):
            User.objects.create_user(
                email=f'pagination{index}@example.com', password='Pass12345!',
                first_name='Page', last_name='User', phone='+79990000000',
            )
        self.client.force_authenticate(user=self.admin)

        response = self.client.get('/api/v1/users/?page_size=5')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 5)
        self.assertGreater(response.data['count'], 25)
        self.assertIsNotNone(response.data['next'])

    def test_swagger_and_schema_are_public(self):
        self.assertEqual(self.client.get('/api/docs/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/api/redoc/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/api/schema/').status_code, status.HTTP_200_OK)

    def test_logout_revokes_refresh_and_access_tokens(self):
        tokens = self.client.post('/api/v1/auth/token/', {
            'email': 'student@example.com', 'password': 'StudentPass123!',
        }, format='json').data

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post('/api/v1/auth/logout/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.client.credentials()
        response = self.client.post('/api/v1/auth/token/refresh/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.get('/api/v1/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_requires_authentication(self):
        response = self.client.post('/api/v1/auth/logout/', {'refresh': 'some.token'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
