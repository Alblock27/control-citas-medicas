"""
URL configuration for ctp project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

# --- IMPORTACIONES PARA SERVIR ARCHIVOS ESTÁTICOS EN DESARROLLO ---
from django.conf import settings
from django.conf.urls.static import static
# ------------------------------------------------------------------

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('citas.urls')),
]

# --- CONFIGURACIÓN CRÍTICA PARA SERVIR STATIC_ROOT/STATICFILES_DIRS EN DEBUG=True ---
# Esta configuración SOLO debe usarse durante el desarrollo.
# En producción, un servidor web como Nginx o Apache es el encargado de servir los estáticos.
if settings.DEBUG:
    # static() usa STATIC_URL como prefijo y STATICFILES_DIRS[0] (que apunta a tu carpeta 'static')
    # como la raíz del documento para buscar archivos estáticos.
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
# ------------------------------------------------------------------------------------