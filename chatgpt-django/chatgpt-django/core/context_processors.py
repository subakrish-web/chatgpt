def user_context(request):
    """
    Add user display name to all template contexts
    """
    if request.user.is_authenticated:
        user_display_name = request.user.first_name or request.user.username
        if not user_display_name:
            user_display_name = request.user.username
    else:
        user_display_name = None
    
    return {
        'user_display_name': user_display_name
    }
