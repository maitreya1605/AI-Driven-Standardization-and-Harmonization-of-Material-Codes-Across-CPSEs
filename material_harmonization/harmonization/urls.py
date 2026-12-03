from django.urls import path
from .views import (
    HarmonizationCreateView,
    HarmonizationDetailView,
    HarmonizationMappingListView,
)

urlpatterns = [
    path('mappings/', HarmonizationMappingListView.as_view(), name='harmonization-mappings'),
    path('create/', HarmonizationCreateView.as_view(), name='harmonization-create'),
    path('<int:pk>/', HarmonizationDetailView.as_view(), name='harmonization-detail'),
]

