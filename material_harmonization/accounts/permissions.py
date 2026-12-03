from rest_framework import permissions


class IsSuperAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superadmin)


class IsAdminOrSuperAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superadmin or request.user.role == 'ADMIN')
        )


class IsReviewerOrAbove(permissions.BasePermission):
    """Allows SUPERADMIN, ADMIN, and REVIEWER to approve/reject duplicates and standards."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_reviewer_or_above
        )


class IsSameOrganizationOrSuperAdmin(permissions.BasePermission):
    """Enforces organization-level data isolation unless user is SUPERADMIN."""

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superadmin:
            return True
        obj_org = getattr(obj, 'organization', None)
        if obj_org is None:
            return False
        return request.user.organization_id == obj_org.id

