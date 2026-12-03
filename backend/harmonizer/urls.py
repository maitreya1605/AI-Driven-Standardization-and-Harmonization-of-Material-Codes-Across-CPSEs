from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('workbench/', views.workbench_view, name='workbench'),
    path('materials/<int:pk>/', views.material_detail_view, name='material-detail'),
    path('materials/<int:pk>/approve/', views.approve_material_action, name='material-approve'),
    path('materials/<int:pk>/reject/', views.reject_material_action, name='material-reject'),
    path('materials/<int:pk>/remap/', views.remap_material_action, name='material-remap'),
    path('standard-codes/', views.standard_codes_view, name='standard-codes'),
    path('standard-codes/<int:pk>/', views.standard_code_detail_view, name='standard-code-detail'),
    path('ai-tester/', views.ai_tester_view, name='ai-tester'),
    path('clustering/', views.cluster_discovery_view, name='clustering'),
    path('upload/', views.catalog_upload_view, name='catalog-upload'),
    path('batch-harmonize/', views.run_batch_harmonization_action, name='batch-harmonize'),
    path('audit/', views.audit_logs_view, name='audit-logs'),
]

