from django.urls import path
from .views import (
    DeduplicationRunView,
    DuplicateCandidateApproveView,
    DuplicateCandidateDetailView,
    DuplicateCandidateListView,
    DuplicateCandidateRejectView,
)

urlpatterns = [
    path('run/', DeduplicationRunView.as_view(), name='dedup-run'),
    path('candidates/', DuplicateCandidateListView.as_view(), name='dedup-candidates'),
    path('candidates/<int:pk>/', DuplicateCandidateDetailView.as_view(), name='dedup-candidate-detail'),
    path('candidates/<int:pk>/approve/', DuplicateCandidateApproveView.as_view(), name='dedup-candidate-approve'),
    path('candidates/<int:pk>/reject/', DuplicateCandidateRejectView.as_view(), name='dedup-candidate-reject'),
]

