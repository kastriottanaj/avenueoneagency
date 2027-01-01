from django import forms
from django.contrib import admin
from django.db.models import Q
from django.utils.html import format_html, format_html_join

from .collective import NICHES
from .models import (
    CampaignBrief,
    ContactMessage,
    CreatorApplication,
    NewsletterSubscriber,
)

admin.site.site_header = "Avenue One Agency"
admin.site.site_title = "Avenue One Agency Admin"
admin.site.index_title = "Welcome to Avenue One Agency Panel"


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "created_at")
    search_fields = ("name", "email", "phone", "message")
    list_filter = ("created_at",)
    ordering = ("-created_at",)


admin.site.register(NewsletterSubscriber)


class NicheFilter(admin.SimpleListFilter):
    """Filter the roster by one content category.

    Niches are stored comma-separated, so a plain substring match would let
    one value match inside another. These four cases are exactly "this value
    is one of the items".
    """

    title = 'niche'
    parameter_name = 'niche'

    def lookups(self, request, model_admin):
        return NICHES

    def queryset(self, request, queryset):
        value = self.value()
        if not value:
            return queryset
        return queryset.filter(
            Q(niches=value)
            | Q(niches__startswith=f'{value},')
            | Q(niches__endswith=f',{value}')
            | Q(niches__contains=f',{value},')
        )


class CreatorApplicationForm(forms.ModelForm):
    """Edit niches as tick boxes rather than as the stored comma-separated text.

    Creators Linda already knows are added by hand here, so the field has to be
    as easy to fill in as it is on the public form.
    """

    niches = forms.MultipleChoiceField(
        choices=NICHES,
        widget=forms.CheckboxSelectMultiple,
        label='Creates in',
    )

    class Meta:
        model = CreatorApplication
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial['niches'] = self.instance.niche_list

    def clean_niches(self):
        return ','.join(self.cleaned_data['niches'])


@admin.register(CreatorApplication)
class CreatorApplicationAdmin(admin.ModelAdmin):
    """The Creator Collective roster.

    Filter by status, niche and audience to build a shortlist for a campaign;
    change the status straight from the list while working through new
    applications.
    """

    form = CreatorApplicationForm
    list_display = (
        "name", "city", "profiles", "audience_size", "niche_summary",
        "status", "created_at",
    )
    list_editable = ("status",)
    list_filter = ("status", NicheFilter, "audience_size", "created_at")
    search_fields = ("name", "email", "city", "instagram", "tiktok", "about", "notes")
    readonly_fields = ("profiles", "created_at")
    ordering = ("-created_at",)
    list_per_page = 50
    fieldsets = (
        ("Roster", {"fields": ("status", "notes")}),
        ("Creator", {"fields": ("name", "email", "city")}),
        ("Work", {
            "fields": (
                "profiles", "instagram", "tiktok", "portfolio_url",
                "audience_size", "niches", "rate_note", "about",
            ),
        }),
        ("Application", {"fields": ("is_adult", "created_at")}),
    )

    @admin.display(description="Profiles")
    def profiles(self, obj):
        # Handles are validated as plain usernames and the portfolio as an
        # http(s) URL on the way in; format_html escapes them again here.
        links = []
        if obj.instagram:
            links.append((f"https://www.instagram.com/{obj.instagram}/", "Instagram"))
        if obj.tiktok:
            links.append((f"https://www.tiktok.com/@{obj.tiktok}", "TikTok"))
        if obj.portfolio_url:
            links.append((obj.portfolio_url, "Portfolio"))
        if not links:
            return "–"
        return format_html_join(
            " · ",
            '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>',
            links,
        )

    @admin.display(description="Creates in")
    def niche_summary(self, obj):
        return ", ".join(obj.niche_labels) or "–"


@admin.register(CampaignBrief)
class CampaignBriefAdmin(admin.ModelAdmin):
    list_display = ("company", "name", "reply", "timeline", "budget", "created_at")
    list_filter = ("timeline", "created_at")
    search_fields = ("company", "name", "email", "plan")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)

    @admin.display(description="Email")
    def reply(self, obj):
        return format_html('<a href="mailto:{0}">{0}</a>', obj.email)
