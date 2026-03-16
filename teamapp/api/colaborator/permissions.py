from rest_framework import permissions


class IsColaboratorOwner(permissions.BasePermission):
    """
    Permission to only allow owners of a colaborator object to view/edit it.
    Superusers can access all objects.
    """
    
    def has_object_permission(self, request, view, obj):
        # Superusers have full access
        if request.user.is_superuser:
            return True
        
        # Check if the user is the owner of the colaborator
        return obj.user == request.user


class IsColaboratorOwnerOrReadOnly(permissions.BasePermission):
    """
    Permission to only allow owners to edit, but everyone can read.
    Superusers can edit all objects.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Superusers have full access
        if request.user.is_superuser:
            return True
        
        # Write permissions only for the owner
        return obj.user == request.user


class IsColaboratorGroupMember(permissions.BasePermission):
    """
    Permission to check if user belongs to 'colaborator' group.
    """
    
    def has_permission(self, request, view):
        # Superusers have full access
        if request.user.is_superuser:
            return True
        
        # Check if user is in colaborator group
        return request.user.groups.filter(name='colaborator').exists()
