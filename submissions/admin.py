from django.contrib import admin
from .models import Submission, SubmissionTestCase, PlagiarismCheck


class SubmissionTestCaseInline(admin.TabularInline):
    model = SubmissionTestCase
    extra = 0
    readonly_fields = ['submission', 'test_case', 'test_case_order', 'status', 
                       'execution_time', 'memory_used', 'actual_output', 'expected_output',
                       'error_message', 'points']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'problem', 'language', 'status', 'score', 
                    'execution_time', 'memory_used', 'submitted_at']
    list_filter = ['status', 'language', 'submitted_at']
    search_fields = ['user__username', 'problem__title', 'code']
    readonly_fields = ['submitted_at', 'judged_at']
    inlines = [SubmissionTestCaseInline]
    date_hierarchy = 'submitted_at'
    
    fieldsets = (
        ('基本信息', {
            'fields': ('user', 'problem', 'contest', 'language')
        }),
        ('代码', {
            'fields': ('code',),
            'classes': ('collapse',)
        }),
        ('评测结果', {
            'fields': ('status', 'score', 'execution_time', 'memory_used', 'error_message')
        }),
        ('时间信息', {
            'fields': ('submitted_at', 'judged_at')
        }),
    )


@admin.register(PlagiarismCheck)
class PlagiarismCheckAdmin(admin.ModelAdmin):
    list_display = ['id', 'submission1', 'submission2', 'similarity_display', 
                    'check_method', 'is_flagged', 'checked_at']
    list_filter = ['check_method', 'is_flagged', 'checked_at']
    search_fields = ['submission1__user__username', 'submission2__user__username']
    readonly_fields = ['submission1', 'submission2', 'similarity', 'check_method', 'checked_at']
    date_hierarchy = 'checked_at'

    def similarity_display(self, obj):
        return f"{obj.similarity:.2%}"
    similarity_display.short_description = '相似度'
