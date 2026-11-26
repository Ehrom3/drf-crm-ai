from rest_framework.routers import DefaultRouter

from apps.crm.views import (
    GradeViewSet,
    ReviewViewSet,
    StudentViewSet,
    StudyGroupViewSet,
    SubjectViewSet,
    TeacherViewSet,
)

router = DefaultRouter()
router.register('subjects', SubjectViewSet, basename='subject')
router.register('teachers', TeacherViewSet, basename='teacher')
router.register('students', StudentViewSet, basename='student')
router.register('groups', StudyGroupViewSet, basename='group')
router.register('grades', GradeViewSet, basename='grade')
router.register('reviews', ReviewViewSet, basename='review')

urlpatterns = router.urls
