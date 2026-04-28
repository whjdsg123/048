from django.contrib import admin
from .models import Contest, ContestParticipation, ContestProblem, ContestSubmission, ContestRanking


class ContestProblemInline(admin.TabularInline):
    model = ContestProblem
    extra = 1
    fields = ['problem', 'problem_order', 'points', 'letter']
    autocomplete_fields = ['problem']


class ContestParticipationInline(admin.TabularInline):
    model = ContestParticipation
    extra = 0
    readonly_fields = ['registered_at', 'total_score', 'total_penalty', 'rank']
    fields = ['user', 'registered_at', 'total_score', 'total_penalty', 'rank']


@admin.register(Contest)
class ContestAdmin(admin.ModelAdmin):
    list_display = ['title', 'start_time', 'end_time', 'status_display', 'is_public', 'created_by', 'created_at']
    list_filter = ['is_public', 'start_time', 'end_time', 'created_at']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['problems']
    inlines = [ContestProblemInline, ContestParticipationInline]
    date_hierarchy = 'start_time'
    
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'description', 'created_by', 'is_public')
        }),
        ('时间设置', {
            'fields': ('start_time', 'end_time')
        }),
        ('密码保护', {
            'fields': ('password',),
            'classes': ('collapse',)
        }),
        ('时间戳', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def status_display(self, obj):
        status = obj.status
        status_styles = {
            'upcoming': 'badge badge-secondary',
            'running': 'badge badge-success',
            'ended': 'badge badge-dark',
        }
        return f'<span class="{status_styles[status]}">{obj.get_status_display()}</span>'
    status_display.short_description = '状态'
    status_display.allow_tags = True

    def get_status_display(self, obj):
        status_map = dict(CONTEST_STATUS_CHOICES)
        return status_map.get(obj.status, obj.status)


@admin.register(ContestParticipation)
class ContestParticipationAdmin(admin.ModelAdmin):
    list_display = ['user', 'contest', 'total_score', 'total_penalty', 'rank', 'registered_at']
    list_filter = ['contest', 'registered_at']
    search_fields = ['user__username', 'contest__title']
    readonly_fields = ['registered_at']


@admin.register(ContestProblem)
class ContestProblemAdmin(admin.ModelAdmin):
    list_display = ['contest', 'letter', 'problem', 'problem_order', 'points']
    list_filter = ['contest']
    search_fields = ['problem__title', 'contest__title']
    ordering = ['contest', 'problem_order']


@admin.register(ContestRanking)
class ContestRankingAdmin(admin.ModelAdmin):
    list_display = ['contest', 'rank', 'participation', 'total_score', 'total_penalty', 'solved_problems']
    list_filter = ['contest']
    search_fields = ['participation__user__username', 'contest__title']
    ordering = ['contest', 'rank']
