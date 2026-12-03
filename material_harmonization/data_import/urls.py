from django.urls import path
from .views import (
    ImportJobDetailView,
    ImportJobErrorsView,
    ImportJobListView,
    ImportUploadView,
)

urlpatterns = [
    path('upload/', ImportUploadView.as_view(), name='import-upload'),
    path('jobs/', ImportJobListView.as_view(), name='import-jobs'),
    path('jobs/<int:pk>/', ImportJobDetailView.as_view(), name='import-job-detail'),
    path('jobs/<int:pk>/errors/', ImportJobErrorsView.as_view(), name='import-job-errors'),
]

