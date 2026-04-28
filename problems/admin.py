from django.contrib import admin
from django import forms
from .models import Problem, TestCase, ProblemHint


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1
    fields = ['input_data', 'expected_output', 'is_sample', 'points']
    widgets = {
        'input_data': forms.Textarea(attrs={'rows': 3}),
        'expected_output': forms.Textarea(attrs={'rows': 3}),
    }


class ProblemHintInline(admin.TabularInline):
    model = ProblemHint
    extra = 1
    fields = ['content', 'order']
    widgets = {
        'content': forms.Textarea(attrs={'rows': 2}),
    }


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'difficulty', 'time_limit', 'memory_limit', 
                    'total_submissions', 'total_accepted', 'acceptance_rate', 'is_public', 'created_at']
    list_filter = ['difficulty', 'is_public', 'created_at']
    search_fields = ['title', 'description']
    filter_horizontal = ['tags']
    readonly_fields = ['total_submissions', 'total_accepted', 'created_at', 'updated_at']
    inlines = [TestCaseInline, ProblemHintInline]
    
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'description', 'difficulty', 'is_public', 'author')
        }),
        ('输入输出', {
            'fields': ('input_description', 'output_description', 'sample_input', 'sample_output')
        }),
        ('限制条件', {
            'fields': ('time_limit', 'memory_limit', 'allowed_languages')
        }),
        ('统计信息', {
            'fields': ('total_submissions', 'total_accepted', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def acceptance_rate(self, obj):
        return f"{obj.acceptance_rate}%"
    acceptance_rate.short_description = '通过率'


@admin.register(TestCase)
class TestCaseAdmin(admin.ModelAdmin):
    list_display = ['id', 'problem', 'is_sample', 'points', 'created_at']
    list_filter = ['is_sample', 'problem', 'created_at']
    search_fields = ['problem__title']
