from rest_framework import serializers


class TopTeacherSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    full_name = serializers.CharField()
    rating = serializers.DecimalField(max_digits=3, decimal_places=2)
    reviews_count = serializers.IntegerField()


class DashboardSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    total_teachers = serializers.IntegerField()
    total_students = serializers.IntegerField()
    total_subjects = serializers.IntegerField()
    total_groups = serializers.IntegerField()
    total_grades = serializers.IntegerField()
    average_grade = serializers.DecimalField(max_digits=5, decimal_places=2)
    top_teachers = TopTeacherSerializer(many=True)
    recent_grades = serializers.ListField(child=serializers.DictField())
