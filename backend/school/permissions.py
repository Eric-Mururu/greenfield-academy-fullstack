from rest_framework.permissions import BasePermission

ADMIN = 'ADMIN'
BURSAR = 'BURSAR'
TEACHER = 'TEACHER'
PARENT = 'PARENT'
STUDENT = 'STUDENT'

STAFF_ROLES = (ADMIN, BURSAR, TEACHER)


def get_role(user):
    """Return the user's role as a string, or None if they have no role.

    Superusers are treated as school administrators. Inactive staff have no role.
    """
    if user is None or not user.is_authenticated:
        return None
    if user.is_superuser:
        return ADMIN

    staff = getattr(user, 'staff_profile', None)
    if staff is not None:
        return staff.role if staff.is_active else None

    if getattr(user, 'parent_profile', None) is not None:
        return PARENT
    if getattr(user, 'student_profile', None) is not None:
        return STUDENT
    return None


class RolePermission(BasePermission):
    """Allow only users whose role is in `allowed_roles`."""
    allowed_roles = ()
    message = 'You do not have permission to perform this action.'

    def has_permission(self, request, view):
        return get_role(request.user) in self.allowed_roles


class IsSchoolAdmin(RolePermission):
    allowed_roles = (ADMIN,)


class IsBursar(RolePermission):
    allowed_roles = (BURSAR, ADMIN)


class IsTeacher(RolePermission):
    allowed_roles = (TEACHER, ADMIN)


class IsStaffMember(RolePermission):
    allowed_roles = STAFF_ROLES


class IsParent(RolePermission):
    allowed_roles = (PARENT,)


class IsStudent(RolePermission):
    allowed_roles = (STUDENT,)
