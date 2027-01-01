from django.db import models

from .collective import AUDIENCE_SIZES, BRIEF_TIMELINES, NICHE_LABELS


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} – {self.email}"


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class CreatorApplication(models.Model):
    """One creator's application to the Creator Collective.

    The table doubles as the roster: `status` moves an application from new to
    on the roster, and the admin list filters on niche, audience and city.
    """

    class Status(models.TextChoices):
        NEW = 'new', 'New'
        ROSTER = 'roster', 'On the roster'
        HOLD = 'hold', 'On hold'
        DECLINED = 'declined', 'Not a fit'

    name = models.CharField(max_length=100)
    email = models.EmailField()
    city = models.CharField(max_length=80)
    # Usernames only, without the @ and without the profile URL.
    instagram = models.CharField(max_length=30, blank=True)
    tiktok = models.CharField(max_length=30, blank=True)
    portfolio_url = models.URLField(
        'media kit or portfolio', max_length=300, blank=True
    )
    audience_size = models.CharField(max_length=20, choices=AUDIENCE_SIZES)
    # Comma-separated niche values. A creator covers several, and this stays
    # filterable on both SQLite and Postgres without a second table.
    niches = models.CharField(max_length=200)
    rate_note = models.CharField('typical rate', max_length=160, blank=True)
    about = models.TextField(blank=True)
    is_adult = models.BooleanField('confirmed 18 or older', default=False)

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    notes = models.TextField(
        'internal notes', blank=True,
        help_text='Only visible here. Never shown to the creator or a brand.',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} – {self.city}'

    @property
    def niche_list(self):
        return [n for n in self.niches.split(',') if n]

    @property
    def niche_labels(self):
        return [NICHE_LABELS.get(n, n) for n in self.niche_list]


class CampaignBrief(models.Model):
    """A brand's request for a creator campaign, from the influencer page."""

    name = models.CharField(max_length=100)
    company = models.CharField('brand or venue', max_length=120)
    email = models.EmailField()
    plan = models.TextField("what they're planning")
    timeline = models.CharField(max_length=20, choices=BRIEF_TIMELINES, blank=True)
    budget = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.company} – {self.name}'
