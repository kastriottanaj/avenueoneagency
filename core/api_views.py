import logging
import re

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.validators import URLValidator, validate_email
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework.response import Response
from rest_framework.views import APIView

from .collective import (
    AUDIENCE_SIZE_LABELS,
    BRIEF_TIMELINE_LABELS,
    NICHE_LABELS,
    NICHES,
)
from .models import (
    CampaignBrief,
    ContactMessage,
    CreatorApplication,
    NewsletterSubscriber,
)

logger = logging.getLogger(__name__)

MAX_NAME = 100
MAX_EMAIL = 254
MAX_PHONE = 30
MAX_MESSAGE = 5000
MAX_CITY = 80
MAX_URL = 300
MAX_RATE = 160
MAX_COMPANY = 120
MAX_BUDGET = 80

# Instagram allows letters, digits, full stops and underscores, up to 30
# characters; TikTok's rules are a subset. Anything outside this is not a
# username, and it is rendered as a link in the admin, so it is checked here.
_HANDLE_RE = re.compile(r'^[A-Za-z0-9._]{1,30}$')
_validate_url = URLValidator(schemes=['http', 'https'])


def _clean_email(value):
    value = str(value or '').strip()[:MAX_EMAIL]
    try:
        validate_email(value)
    except ValidationError:
        return None
    return value


def _clean_line(value, limit):
    """A single-line text value: whitespace collapsed, length capped.

    Collapsing removes line breaks, which Django refuses in an email subject.
    """
    return ' '.join(str(value or '').split())[:limit]


def _clean_handle(value, host):
    """Reduce whatever was typed to a bare username.

    Creators paste `@name`, `name`, or a whole profile link. Returns the
    username, an empty string when nothing was given, or None when the value
    cannot be a username.
    """
    value = str(value or '').strip()
    if not value:
        return ''
    match = re.search(rf'{re.escape(host)}/@?([^/?#\s]+)', value, re.IGNORECASE)
    if match:
        value = match.group(1)
    value = value.lstrip('@').rstrip('/')
    return value if _HANDLE_RE.match(value) else None


def _clean_url(value):
    """An http(s) URL, an empty string when blank, or None when invalid."""
    value = str(value or '').strip()[:MAX_URL]
    if not value:
        return ''
    if not re.match(r'^https?://', value, re.IGNORECASE):
        # "mysite.com/kit" is what people type; only a web link is accepted.
        value = f'https://{value}'
    try:
        _validate_url(value)
    except ValidationError:
        return None
    return value


def _notify(subject, body, reply_to):
    """Email the agency inbox about a new submission.

    Sent FROM our own authenticated address with the visitor in Reply-To, for
    the SPF/DMARC reason given in ContactView. The record is already saved, so
    a delivery failure is logged rather than shown to the visitor.
    """
    try:
        EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.CONTACT_RECEIVER_EMAIL],
            reply_to=[reply_to],
        ).send(fail_silently=False)
    except Exception:
        logger.exception('Notification email failed: %s', subject)


def _error(message, field):
    return Response({'error': message, 'field': field}, status=400)


def _is_bot(request):
    """Hidden honeypot field. A real browser leaves it empty; bots fill everything."""
    return bool((request.data.get('website') or '').strip())


class ContactView(APIView):
    throttle_scope = 'contact'

    def post(self, request):
        if _is_bot(request):
            # Behave exactly like success so the bot has no signal to adapt to.
            logger.info('Contact honeypot triggered')
            return Response({'success': True})

        name = (request.data.get('name') or '').strip()[:MAX_NAME]
        phone = (request.data.get('phone') or '').strip()[:MAX_PHONE]
        message = (request.data.get('message') or '').strip()[:MAX_MESSAGE]
        email = _clean_email(request.data.get('email'))

        if not name or not message:
            return Response({'error': 'Name and message are required.'}, status=400)
        if not email:
            return Response({'error': 'Enter a valid email address.'}, status=400)

        ContactMessage.objects.create(
            name=name, email=email, phone=phone, message=message
        )

        body = message
        if phone:
            body = f'Phone: {phone}\n\n{message}'
        body = f'From: {name} <{email}>\n{body}'

        try:
            EmailMessage(
                subject=f'New contact request from {name}',
                body=body,
                # Send FROM our own authenticated address, not the visitor's.
                # Using the visitor's address as the sender fails SPF/DMARC
                # alignment for their domain and gets the mail spam-filtered.
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[settings.CONTACT_RECEIVER_EMAIL],
                reply_to=[email],
            ).send(fail_silently=False)
        except Exception:
            # The lead is already persisted, so the visitor is told the truth.
            # Previously this was `except Exception: pass`, which meant a broken
            # mailbox silently swallowed every notification with no trace.
            logger.exception('Contact notification email failed for %s', email)

        return Response({'success': True})


class NewsletterView(APIView):
    throttle_scope = 'newsletter'

    def post(self, request):
        if _is_bot(request):
            logger.info('Newsletter honeypot triggered')
            return Response({'success': True})

        email = _clean_email(request.data.get('email'))
        if not email:
            return Response({'error': 'Enter a valid email address.'}, status=400)

        _, created = NewsletterSubscriber.objects.get_or_create(email=email)

        if created:
            try:
                EmailMessage(
                    subject='Successfully subscribed to the newsletter',
                    body='Thank you for subscribing to our newsletter!',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[email],
                ).send(fail_silently=False)
            except Exception:
                logger.exception('Newsletter confirmation email failed for %s', email)

        return Response({'success': True})


class CreatorApplicationView(APIView):
    """A creator applying to the Creator Collective."""

    throttle_scope = 'creator_application'

    def post(self, request):
        if _is_bot(request):
            logger.info('Creator application honeypot triggered')
            return Response({'success': True})

        data = request.data
        name = _clean_line(data.get('name'), MAX_NAME)
        email = _clean_email(data.get('email'))
        city = _clean_line(data.get('city'), MAX_CITY)
        instagram = _clean_handle(data.get('instagram'), 'instagram.com')
        tiktok = _clean_handle(data.get('tiktok'), 'tiktok.com')
        portfolio_url = _clean_url(data.get('portfolio_url'))
        audience_size = str(data.get('audience_size') or '').strip()
        rate_note = _clean_line(data.get('rate_note'), MAX_RATE)
        about = str(data.get('about') or '').strip()[:MAX_MESSAGE]

        raw_niches = data.get('niches') or []
        if not isinstance(raw_niches, (list, tuple)):
            raw_niches = []
        # Keep the form's own order and drop anything it does not offer.
        niches = [value for value, _ in NICHES if value in raw_niches]

        if not name:
            return _error('Name is required.', 'name')
        if not email:
            return _error('Enter a valid email address.', 'email')
        if not city:
            return _error('Tell us where you are based.', 'city')
        if instagram is None:
            return _error('Enter your Instagram username, for example @yourname.', 'instagram')
        if tiktok is None:
            return _error('Enter your TikTok username, for example @yourname.', 'tiktok')
        if portfolio_url is None:
            return _error('Enter a valid link to your media kit or portfolio.', 'portfolio_url')
        if not (instagram or tiktok or portfolio_url):
            return _error(
                'Add at least one place we can see your work: Instagram, TikTok '
                'or a portfolio link.',
                'instagram',
            )
        if audience_size not in AUDIENCE_SIZE_LABELS:
            return _error('Choose your audience size.', 'audience_size')
        if not niches:
            return _error('Choose at least one category you create in.', 'niches')
        if data.get('is_adult') is not True:
            return _error('You must be 18 or older to apply.', 'is_adult')

        application = CreatorApplication.objects.create(
            name=name,
            email=email,
            city=city,
            instagram=instagram,
            tiktok=tiktok,
            portfolio_url=portfolio_url,
            audience_size=audience_size,
            niches=','.join(niches),
            rate_note=rate_note,
            about=about,
            is_adult=True,
        )

        lines = [
            'New Creator Collective application',
            '',
            f'Name: {name}',
            f'Email: {email}',
            f'Based in: {city}',
        ]
        if instagram:
            lines.append(f'Instagram: https://www.instagram.com/{instagram}/')
        if tiktok:
            lines.append(f'TikTok: https://www.tiktok.com/@{tiktok}')
        if portfolio_url:
            lines.append(f'Media kit or portfolio: {portfolio_url}')
        lines.append(f'Audience: {AUDIENCE_SIZE_LABELS[audience_size]}')
        lines.append('Creates in: ' + ', '.join(NICHE_LABELS[n] for n in niches))
        if rate_note:
            lines.append(f'Typical rate: {rate_note}')
        if about:
            lines += ['', 'About:', about]
        lines += [
            '',
            'Review in the admin: ' + request.build_absolute_uri(
                reverse('admin:core_creatorapplication_change', args=[application.pk])
            ),
        ]

        _notify(
            subject=f'New creator application from {name}',
            body='\n'.join(lines),
            reply_to=email,
        )
        return Response({'success': True})


class CampaignBriefView(APIView):
    """A brand asking for a creator campaign."""

    throttle_scope = 'campaign_brief'

    def post(self, request):
        if _is_bot(request):
            logger.info('Campaign brief honeypot triggered')
            return Response({'success': True})

        data = request.data
        name = _clean_line(data.get('name'), MAX_NAME)
        company = _clean_line(data.get('company'), MAX_COMPANY)
        email = _clean_email(data.get('email'))
        plan = str(data.get('plan') or '').strip()[:MAX_MESSAGE]
        timeline = str(data.get('timeline') or '').strip()
        budget = _clean_line(data.get('budget'), MAX_BUDGET)

        if not name:
            return _error('Name is required.', 'name')
        if not company:
            return _error('Tell us the brand or venue.', 'company')
        if not email:
            return _error('Enter a valid email address.', 'email')
        if not plan:
            return _error('Tell us what you are planning.', 'plan')
        if timeline and timeline not in BRIEF_TIMELINE_LABELS:
            return _error('Choose a timeline from the list.', 'timeline')

        brief = CampaignBrief.objects.create(
            name=name,
            company=company,
            email=email,
            plan=plan,
            timeline=timeline,
            budget=budget,
        )

        lines = [
            'New creator campaign brief',
            '',
            f'Name: {name}',
            f'Brand or venue: {company}',
            f'Email: {email}',
        ]
        if timeline:
            lines.append(f'Timeline: {BRIEF_TIMELINE_LABELS[timeline]}')
        if budget:
            lines.append(f'Budget: {budget}')
        lines += [
            '',
            'What they are planning:',
            plan,
            '',
            'Open in the admin: ' + request.build_absolute_uri(
                reverse('admin:core_campaignbrief_change', args=[brief.pk])
            ),
        ]

        _notify(
            subject=f'New campaign brief from {company}',
            body='\n'.join(lines),
            reply_to=email,
        )
        return Response({'success': True})
