from django.urls import path
from . import web_views

urlpatterns = [
    path('login/', web_views.login_view, name='portal-login'),
    path('logout/', web_views.logout_view, name='portal-logout'),
    path('', web_views.dashboard_view, name='portal-dashboard'),
    path('materials/', web_views.materials_view, name='portal-materials'),
    path('materials/<int:pk>/delete/', web_views.material_delete_action, name='portal-material-delete'),
    path('materials/<int:pk>/standardize/', web_views.material_generate_standard_action, name='portal-material-standardize'),
    path('duplicates/', web_views.duplicates_view, name='portal-duplicates'),
    path('duplicates/run/', web_views.run_deduplication_action, name='portal-dedup-run'),
    path('duplicates/<int:pk>/approve/', web_views.approve_duplicate_action, name='portal-dedup-approve'),
    path('duplicates/<int:pk>/reject/', web_views.reject_duplicate_action, name='portal-dedup-reject'),
    path('standardization/', web_views.standardization_view, name='portal-standardization'),
    path('standardization/<int:pk>/approve/', web_views.approve_standard_action, name='portal-standard-approve'),
    path('import/', web_views.import_view, name='portal-import'),
    path('audit/', web_views.audit_view, name='portal-audit'),
]

