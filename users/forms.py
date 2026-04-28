from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, label='邮箱')
    nickname = forms.CharField(max_length=50, required=False, label='昵称')

    class Meta:
        model = User
        fields = ['username', 'email', 'nickname', 'password1', 'password2']
        labels = {
            'username': '用户名',
            'password1': '密码',
            'password2': '确认密码',
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('该邮箱已被注册')
        return email


class UserProfileForm(UserChangeForm):
    password = None
    
    class Meta:
        model = User
        fields = ['email', 'nickname', 'avatar', 'bio']
        labels = {
            'email': '邮箱',
            'nickname': '昵称',
            'avatar': '头像',
            'bio': '个人简介',
        }
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }
