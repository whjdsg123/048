from django import forms
from .models import Discussion, DiscussionReply, Solution, SolutionComment
from taggit.forms import TagWidget


class DiscussionForm(forms.ModelForm):
    class Meta:
        model = Discussion
        fields = ['title', 'content', 'problem', 'tags']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'rows': 10, 'class': 'form-control markdown-editor'}),
            'problem': forms.Select(attrs={'class': 'form-control'}),
            'tags': TagWidget(attrs={'class': 'form-control'}),
        }
        labels = {
            'title': '标题',
            'content': '内容',
            'problem': '相关题目（可选）',
            'tags': '标签',
        }


class DiscussionReplyForm(forms.ModelForm):
    class Meta:
        model = DiscussionReply
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }
        labels = {
            'content': '回复内容',
        }


class SolutionForm(forms.ModelForm):
    class Meta:
        model = Solution
        fields = ['title', 'content', 'problem', 'language', 'code', 
                  'tags', 'time_complexity', 'space_complexity', 'difficulty_rating']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'rows': 10, 'class': 'form-control markdown-editor'}),
            'problem': forms.Select(attrs={'class': 'form-control'}),
            'language': forms.Select(attrs={'class': 'form-control'}),
            'code': forms.Textarea(attrs={'rows': 15, 'class': 'form-control code-editor'}),
            'tags': TagWidget(attrs={'class': 'form-control'}),
            'time_complexity': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '例如: O(n)'}),
            'space_complexity': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '例如: O(1)'}),
            'difficulty_rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 10}),
        }
        labels = {
            'title': '题解标题',
            'content': '题解内容',
            'problem': '相关题目',
            'language': '编程语言',
            'code': '代码示例',
            'tags': '标签',
            'time_complexity': '时间复杂度',
            'space_complexity': '空间复杂度',
            'difficulty_rating': '难度自评 (1-10)',
        }


class SolutionCommentForm(forms.ModelForm):
    class Meta:
        model = SolutionComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }
        labels = {
            'content': '评论内容',
        }
