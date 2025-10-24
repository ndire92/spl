from .models import CustomUser

def pending_users_count(request):
    if request.user.is_authenticated and request.user.role == 'admin':
        pending_users = CustomUser.objects.filter(is_active=False)
        return {'pending_users': pending_users}
    return {'pending_users': []}
