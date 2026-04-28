from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(url='/problems/', permanent=False), name='home'),
    path('users/', include('users.urls')),
    path('problems/', include('problems.urls')),
    path('submissions/', include('submissions.urls')),
    path('contests/', include('contests.urls')),
    path('discussions/', include('discussions.urls')),
    path('markdownx/', include('markdownx.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
