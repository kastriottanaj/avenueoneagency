from django.urls import path
from .api_views import (
    CampaignBriefView,
    ContactView,
    CreatorApplicationView,
    NewsletterView,
)

urlpatterns = [
    path('contact/', ContactView.as_view(), name='api_contact'),
    path('newsletter/', NewsletterView.as_view(), name='api_newsletter'),
    path('creators/apply/', CreatorApplicationView.as_view(), name='api_creator_application'),
    path('campaign-brief/', CampaignBriefView.as_view(), name='api_campaign_brief'),
]
