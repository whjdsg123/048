from django.contrib import admin
from .models import (
    Discussion, DiscussionReply, Solution, SolutionComment,
    DiscussionLike, SolutionLike
)


class DiscussionReplyInline(admin.TabularInline):
    model = DiscussionReply
    extra = 0
    fields = ['author', 'content', 'like_count', 'is_accepted', 'created_at']
    readonly_fields = ['created_at']


class SolutionCommentInline(admin.TabularInline):
    model = SolutionComment
    extra = 0
    fields = ['author', 'content', 'like_count', 'created_at']
    readonly_fields = ['created_at']


@admin.register(Discussion)
class DiscussionAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'problem', 'view_count', 'like_count', 
                    'reply_count', 'is_official', 'is_pinned', 'is_locked', 'created_at']
    list_filter = ['is_official', 'is_pinned', 'is_locked', 'created_at']
    search_fields = ['title', 'content', 'author__username']
    readonly_fields = ['view_count', 'like_count', 'reply_count', 'created_at', 'updated_at']
    filter_horizontal = ['tags']
    inlines = [DiscussionReplyInline]
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'content', 'author', 'problem', 'tags')
        }),
        ('状态设置', {
            'fields': ('is_official', 'is_pinned', 'is_locked')
        }),
        ('统计信息', {
            'fields': ('view_count', 'like_count', 'reply_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Solution)
class SolutionAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'problem', 'language', 'view_count', 
                    'like_count', 'comment_count', 'is_official', 'is_pinned', 'created_at']
    list_filter = ['is_official', 'is_pinned', 'is_approved', 'language', 'created_at']
    search_fields = ['title', 'content', 'author__username', 'problem__title']
    readonly_fields = ['view_count', 'like_count', 'comment_count', 'created_at', 'updated_at']
    filter_horizontal = ['tags']
    inlines = [SolutionCommentInline]
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'content', 'author', 'problem', 'tags')
        }),
        ('代码与复杂度', {
            'fields': ('language', 'code', 'time_complexity', 'space_complexity', 'difficulty_rating')
        }),
        ('状态设置', {
            'fields': ('is_official', 'is_pinned', 'is_approved')
        }),
        ('统计信息', {
            'fields': ('view_count', 'like_count', 'comment_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(DiscussionLike)
class DiscussionLikeAdmin(admin.ModelAdmin):
    list_display = ['discussion', 'user', 'created_at']
    list_filter = ['created_at']
    search_fields = ['discussion__title', 'user__username']
    readonly_fields = ['created_at']


@admin.register(SolutionLike)
class SolutionLikeAdmin(admin.ModelAdmin):
    list_display = ['solution', 'user', 'created_at']
    list_filter = ['created_at']
    search_fields = ['solution__title', 'user__username']
    readonly_fields = ['created_at']
