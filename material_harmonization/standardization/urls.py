from django.urls import path
from .views import (
    StandardizationApproveView,
    StandardizationGenerateView,
    StandardizationPendingListView,
)

urlpatterns = [
    path('generate/', StandardizationGenerateView.as_view(), name='standardization-generate'),
    path('pending/', StandardizationPendingListView.as_view(), name='standardization-pending'),
    path('<int:pk>/approve/', StandardizationApproveView.as_view(), name='standardization-approve'),
]

