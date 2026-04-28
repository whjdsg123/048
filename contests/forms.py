from django import forms
from django.utils import timezone
from .models import Contest, ContestProblem


class ContestForm(forms.ModelForm):
    class Meta:
        model = Contest
        fields = ['title', 'description', 'start_time', 'end_time', 'is_public', 'password']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'password': forms.PasswordInput(attrs={'placeholder': '留空则不需要密码'}),
        }
        labels = {
            'title': '比赛标题',
            'description': '比赛描述',
            'start_time': '开始时间',
            'end_time': '结束时间',
            'is_public': '是否公开',
            'password': '比赛密码',
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        
        if start_time and end_time:
            if start_time >= end_time:
                raise forms.ValidationError('开始时间必须早于结束时间')
            if end_time - start_time < timezone.timedelta(minutes=10):
                raise forms.ValidationError('比赛时长至少需要10分钟')
        
        return cleaned_data


class ContestPasswordForm(forms.Form):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label='比赛密码'
    )
