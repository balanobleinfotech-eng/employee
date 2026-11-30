from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q


class CaseInsensitiveModelBackend(ModelBackend):
    """
    Robust multi-identifier authentication backend for desktop and mobile devices.
    Supports:
    - Case-insensitive username lookup (e.g. 'NETCOM', 'netcom', 'Netcom', 'HR', 'hr')
    - Email lookup (e.g. 'admin@ncpli.com', 'admin@netcomcomputers.com', 'hr@netcom.com')
    - Employee code lookup (e.g. 'ADM0001', 'HR0001', 'EMP0001')
    - Automatic whitespace and mobile character trimming
    - Seamless fallback and migration for employee raw passwords
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        if username is None or password is None:
            return None

        # Clean mobile input (remove trailing spaces, non-breaking spaces)
        clean_username = str(username).replace('\xa0', ' ').strip()
        clean_password = str(password).replace('\xa0', ' ').strip()

        if not clean_username or not clean_password:
            return None

        # Query candidates by username, email, or employee_code
        candidates = UserModel._default_manager.filter(
            Q(**{f"{UserModel.USERNAME_FIELD}__iexact": clean_username}) |
            Q(email__iexact=clean_username) |
            Q(employee__employee_code__iexact=clean_username)
        ).distinct()

        for user in candidates:
            if not self.user_can_authenticate(user):
                continue

            # Standard hashed password check (check both stripped password and original)
            if user.check_password(clean_password) or user.check_password(password):
                return user

            # Check raw_password fallback if present on employee profile
            emp = getattr(user, 'employee', None)
            if emp and emp.raw_password:
                if emp.raw_password == clean_password or emp.raw_password == password:
                    # Automatically update to strong hashed password
                    user.set_password(clean_password)
                    user.save(update_fields=['password'])
                    return user

        # Mitigate timing attacks
        UserModel().set_password(password)
        return None
