from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """Object must have `user` or `client` matching request.user for writes."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        owner = getattr(obj, "user", None) or getattr(obj, "client", None)
        return owner == request.user


class IsClient(BasePermission):
    """Booking/client-scoped actions — object.client == request.user."""

    def has_object_permission(self, request, view, obj):
        client = getattr(obj, "client", None)
        return client is not None and client == request.user


class IsExpert(BasePermission):
    """Expert-scoped actions — object.expert == request.user."""

    def has_object_permission(self, request, view, obj):
        expert = getattr(obj, "expert", None) or getattr(obj, "expert_user", None)
        if expert is None and hasattr(obj, "expert_profile"):
            expert = getattr(obj.expert_profile, "user", None)
        return expert is not None and expert == request.user
