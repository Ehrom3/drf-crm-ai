from django_filters import rest_framework as filters

from apps.users.models import Role, User


class UserFilter(filters.FilterSet):
    email = filters.CharFilter(lookup_expr='icontains')
    role = filters.ChoiceFilter(choices=Role.choices)
    joined_after = filters.DateFilter(field_name='date_joined', lookup_expr='date__gte')
    joined_before = filters.DateFilter(field_name='date_joined', lookup_expr='date__lte')

    class Meta:
        model = User
        fields = ('role', 'is_active', 'is_staff', 'email')
