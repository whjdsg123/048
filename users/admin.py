from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserStatistics


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'nickname', 'rating', 'solved_problems', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_active', 'created_at')
    search_fields = ('username', 'email', 'nickname')
    ordering = ('-rating', '-created_at')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('个人信息', {'fields': ('email', 'nickname', 'avatar', 'bio')}),
        ('统计信息', {'fields': ('solved_problems', 'total_submissions', 'rating')}),
        ('权限', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('重要日期', {'fields': ('last_login', 'created_at', 'updated_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )


@admin.register(UserStatistics)
class UserStatisticsAdmin(admin.ModelAdmin):
    list_display = ('user', 'total_accepted', 'contest_participations', 'best_rank')
    list_filter = ('contest_participations',)
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
