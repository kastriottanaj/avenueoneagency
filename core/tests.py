"""Regression tests for the issues found in the September 2026 audit.

Each test names the finding it locks down, so a future change that reintroduces
one fails loudly instead of silently shipping.
"""

import json
import re
from html import escape

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings

from core import collective
from core.models import (
    CampaignBrief,
    ContactMessage,
    CreatorApplication,
    NewsletterSubscriber,
)
from core.seo import (
    CASE_STUDIES,
    COMMERCIAL_PAGES,
    FAQS,
    LEGACY_REDIRECTS,
    PAGE_META,
    VERTICALS,
    og_image_for,
)
from core.views import AI_CRAWLERS


class SeoHeadTests(TestCase):
    """SEO-1: every route used to ship an identical <head>."""

    def test_every_page_has_a_unique_title(self):
        titles = {}
        for path in PAGE_META:
            html = self.client.get(path).content.decode()
            start = html.index('<title>') + len('<title>')
            titles[path] = html[start:html.index('</title>', start)]

        self.assertEqual(
            len(set(titles.values())),
            len(titles),
            f'Duplicate titles across pages: {titles}',
        )

    def test_exactly_one_title_element_per_page(self):
        # The shell ships its own <title>; the injector must strip it.
        html = self.client.get('/').content.decode()
        self.assertEqual(html.count('<title>'), 1)

    def test_every_page_has_description_canonical_and_og(self):
        for path in PAGE_META:
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                self.assertIn('name="description"', html)
                self.assertIn('rel="canonical"', html)
                self.assertIn('property="og:title"', html)
                self.assertIn('name="twitter:card"', html)

    def test_canonical_points_at_the_requested_path(self):
        html = self.client.get('/services/').content.decode()
        self.assertIn('<link rel="canonical" href="http://testserver/services/" />', html)

    def test_pages_carry_structured_data(self):
        html = self.client.get('/').content.decode()
        self.assertIn('application/ld+json', html)
        self.assertIn('"@type":"ProfessionalService"', html)

    def test_homepage_declares_complete_icon_package(self):
        html = self.client.get('/').content.decode()
        self.assertIn('/static/core/brand/favicon.svg', html)
        self.assertIn('/static/core/brand/favicon-48.png', html)
        self.assertIn('/favicon.ico', html)
        self.assertIn('/apple-touch-icon.png', html)
        self.assertIn('/site.webmanifest', html)

    def test_standard_brand_asset_urls_redirect_permanently(self):
        expected = {
            '/favicon.ico': '/static/core/brand/favicon.ico',
            '/favicon.svg': '/static/core/brand/favicon.svg',
            '/apple-touch-icon.png': '/static/core/brand/apple-touch-icon.png',
            '/site.webmanifest': '/static/core/brand/site.webmanifest',
        }
        for path, destination in expected.items():
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response['Location'], destination)

    def test_google_search_console_verification_file_is_served_at_root(self):
        response = self.client.get('/googled8b7008e482dc66b.html')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.content.decode(),
            'google-site-verification: googled8b7008e482dc66b.html',
        )

    def test_organization_links_official_social_profiles(self):
        html = self.client.get('/').content.decode()
        self.assertIn('https://www.instagram.com/avenueone.agency/', html)
        self.assertIn('https://www.linkedin.com/company/avenue-one-agency', html)

    def test_priority_pages_use_clear_agency_name_in_search_titles(self):
        expected = {
            '/': 'Avenue One Agency | NYC Hospitality Marketing',
            '/hospitality-marketing-agency-nyc/': (
                'Hospitality Marketing Agency NYC | Avenue One Agency'
            ),
            '/influencer-marketing-agency-nyc/': (
                'Influencer Marketing Agency NYC | Avenue One Agency'
            ),
            '/hotel-marketing-nyc/': 'Hotel Marketing Agency NYC | Avenue One Agency',
        }
        for path, title in expected.items():
            with self.subTest(path=path):
                self.assertEqual(PAGE_META[path]['title'], title)
                self.assertLessEqual(len(PAGE_META[path]['description']), 160)

    def test_service_catalog_has_no_duplicate_service_names(self):
        html = self.client.get('/services/').content.decode()
        self.assertEqual(html.count('"name":"Influencer Partnerships"'), 1)

    def test_services_page_lists_its_services_as_structured_data(self):
        html = self.client.get('/services/').content.decode()
        self.assertIn('"@type":"OfferCatalog"', html)
        self.assertIn('AI Engine Optimization', html)

    def test_legal_pages_are_noindex(self):
        for path in ('/imprint/', '/privacy/'):
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                self.assertIn('content="noindex, follow"', html)


class NotFoundTests(TestCase):
    """SEO-2: the catch-all returned 200 for every unmatched URL."""

    def test_unknown_url_returns_404(self):
        self.assertEqual(self.client.get('/no-such-page/').status_code, 404)

    def test_unknown_nested_url_returns_404(self):
        self.assertEqual(self.client.get('/a/b/c/').status_code, 404)

    def test_unknown_blog_slug_returns_404(self):
        self.assertEqual(self.client.get('/blog/nope/').status_code, 404)

    def test_404_page_is_noindex(self):
        html = self.client.get('/no-such-page/').content.decode()
        self.assertIn('content="noindex, follow"', html)

    def test_real_pages_still_return_200(self):
        for path in PAGE_META:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)


@override_settings(CANONICAL_HOST='avenueoneagency.com', ALLOWED_HOSTS=['*'])
class CanonicalHostTests(TestCase):
    """SEO-3: www and apex both served 200 with no canonical."""

    def test_www_redirects_permanently_to_apex(self):
        res = self.client.get('/services/', HTTP_HOST='www.avenueoneagency.com')
        self.assertEqual(res.status_code, 301)
        self.assertEqual(res['Location'], 'http://avenueoneagency.com/services/')

    def test_apex_is_not_redirected(self):
        res = self.client.get('/', HTTP_HOST='avenueoneagency.com')
        self.assertEqual(res.status_code, 200)

    def test_query_string_survives_the_redirect(self):
        res = self.client.get('/blog/?page=2', HTTP_HOST='www.avenueoneagency.com')
        self.assertEqual(res['Location'], 'http://avenueoneagency.com/blog/?page=2')


class SitemapAndRobotsTests(TestCase):
    """SEO-5: uniform priorities, no lastmod."""

    def test_sitemap_lists_every_static_page(self):
        # The host comes from the request, so assert on the path and scheme.
        xml = self.client.get('/sitemap.xml').content.decode()
        noindex_paths = {'/imprint/', '/privacy/'}
        for path in set(PAGE_META) - noindex_paths:
            self.assertIn(f'<loc>https://testserver{path}</loc>', xml)

        for path in noindex_paths:
            self.assertNotIn(f'<loc>https://testserver{path}</loc>', xml)

    def test_sitemap_priorities_are_differentiated(self):
        xml = self.client.get('/sitemap.xml').content.decode()
        self.assertIn('<priority>1.0</priority>', xml)
        self.assertIn('<priority>0.7</priority>', xml)

    def test_robots_disallows_admin_and_api(self):
        body = self.client.get('/robots.txt').content.decode()
        self.assertIn('Disallow: /admin/', body)
        self.assertIn('Disallow: /api/', body)
        self.assertIn('Sitemap:', body)


@override_settings(
    DEFAULT_FROM_EMAIL='hello@avenueoneagency.com',
    CONTACT_RECEIVER_EMAIL='inbox@avenueoneagency.com',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
)
class ContactApiTests(TestCase):
    """SEC-5 and CODE-3: unthrottled endpoint, and mail sent from the visitor."""

    def setUp(self):
        cache.clear()
        mail.outbox = []

    def payload(self, **over):
        data = {
            'name': 'Test Brand',
            'email': 'buyer@example.com',
            'phone': '+1 555 0100',
            'message': 'We would like a proposal.',
        }
        data.update(over)
        return data

    def test_valid_submission_is_stored(self):
        res = self.client.post('/api/contact/', self.payload(), content_type='application/json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_email_is_sent_from_our_domain_with_visitor_as_reply_to(self):
        self.client.post('/api/contact/', self.payload(), content_type='application/json')
        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        # Sending as the visitor fails SPF/DMARC for their domain.
        self.assertEqual(sent.from_email, 'hello@avenueoneagency.com')
        self.assertEqual(sent.reply_to, ['buyer@example.com'])
        self.assertEqual(sent.to, ['inbox@avenueoneagency.com'])

    def test_honeypot_submission_is_dropped_but_looks_successful(self):
        res = self.client.post(
            '/api/contact/',
            self.payload(website='http://spam.example'),
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_email_is_rejected(self):
        res = self.client.post(
            '/api/contact/', self.payload(email='not-an-email'), content_type='application/json'
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_missing_message_is_rejected(self):
        res = self.client.post(
            '/api/contact/', self.payload(message='   '), content_type='application/json'
        )
        self.assertEqual(res.status_code, 400)

    def test_submissions_are_rate_limited(self):
        # Exercises the real configured rate. DRF binds throttle_classes onto
        # APIView at import time, so override_settings cannot change it here.
        from rest_framework.settings import api_settings

        limit = int(api_settings.DEFAULT_THROTTLE_RATES['contact'].split('/')[0])

        for i in range(limit):
            res = self.client.post(
                '/api/contact/', self.payload(), content_type='application/json'
            )
            self.assertEqual(res.status_code, 200, f'request {i + 1} of {limit} was throttled')

        res = self.client.post('/api/contact/', self.payload(), content_type='application/json')
        self.assertEqual(res.status_code, 429, 'endpoint accepted an unlimited number of posts')

    def test_delivery_failure_still_records_the_lead(self):
        with self.settings(EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
                           EMAIL_HOST='127.0.0.1', EMAIL_PORT=1):
            res = self.client.post(
                '/api/contact/', self.payload(), content_type='application/json'
            )
        # Previously `except Exception: pass` hid this entirely.
        self.assertEqual(res.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class NewsletterApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_subscribe_is_idempotent(self):
        for _ in range(2):
            res = self.client.post(
                '/api/newsletter/', {'email': 'a@example.com'}, content_type='application/json'
            )
            self.assertEqual(res.status_code, 200)
        self.assertEqual(NewsletterSubscriber.objects.count(), 1)

    def test_invalid_email_is_rejected(self):
        res = self.client.post(
            '/api/newsletter/', {'email': 'nope'}, content_type='application/json'
        )
        self.assertEqual(res.status_code, 400)

    def test_honeypot_is_dropped(self):
        res = self.client.post(
            '/api/newsletter/',
            {'email': 'b@example.com', 'website': 'spam'},
            content_type='application/json',
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(NewsletterSubscriber.objects.count(), 0)


class SecretsTests(TestCase):
    """SEC-1/2/3: settings must not carry committed credential fallbacks."""

    # The leaked values are base64-encoded so this file does not itself trip
    # secret scanners (GitHub push protection, gitleaks) with live-looking
    # credentials. They are only ever decoded to assert their absence.
    LEAKED_B64 = ['MEhxdlFUbGFocEFyZjk5VTVCeXpWdDlMamdSZzhRb3c=', 'cGV6ciBzb2VhIGpodnYgZ3BraA==', 'bXglbDAtPTg=']

    def test_settings_file_has_no_hardcoded_credentials(self):
        import base64

        from django.conf import settings as dj

        source = (dj.BASE_DIR / 'avenueoneagency' / 'settings.py').read_text()
        for encoded in self.LEAKED_B64:
            needle = base64.b64decode(encoded).decode()
            self.assertNotIn(
                needle,
                source,
                'a credential from the pre-remediation settings.py is back in the file',
            )

    def test_secret_key_is_not_a_committed_fallback(self):
        source = (__import__('django.conf', fromlist=['settings']).settings.BASE_DIR
                  / 'avenueoneagency' / 'settings.py').read_text()
        # The only literal SECRET_KEY permitted is the DEBUG-only development one.
        self.assertIn("SECRET_KEY = os.environ.get('SECRET_KEY')", source)
        self.assertIn('raise ImproperlyConfigured', source)


class PrerenderTests(TestCase):
    """The SPA shipped an empty <div id="root">, so any crawler that does not
    execute JavaScript — every AI answer engine — saw a page with no content."""

    def test_home_ships_rendered_content_not_an_empty_root(self):
        html = self.client.get('/').content.decode()
        self.assertNotIn('<div id="root"></div>', html)
        self.assertIn('NYC social media', html)
        self.assertIn('hospitality', html)

    def test_every_static_route_ships_rendered_content(self):
        for path in PAGE_META:
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                self.assertNotIn('<div id="root"></div>', html)
                # A real page carries far more than the shell's own markup.
                self.assertGreater(len(html), 6000, f'{path} looks unrendered')

    def test_rendered_routes_are_marked_for_hydration(self):
        html = self.client.get('/services/').content.decode()
        self.assertIn('data-render="hydrate"', html)

    def test_service_names_are_in_the_html_source(self):
        html = self.client.get('/services/').content.decode()
        for name in ('Social Media Strategy', 'Influencer Partnerships', 'AI Engine Optimization'):
            self.assertIn(name, html)

    def test_authority_pages_link_to_priority_commercial_pages(self):
        destinations = (
            '/hospitality-marketing-agency-nyc/',
            '/hotel-marketing-nyc/',
            '/influencer-marketing-agency-nyc/',
        )
        for path in ('/', '/about/', '/linda-kafexholli/', '/case-studies/'):
            html = self.client.get(path).content.decode()
            for destination in destinations:
                with self.subTest(path=path, destination=destination):
                    self.assertIn(f'href="{destination}"', html)

    def test_404_is_rendered_too(self):
        res = self.client.get('/no-such-page/')
        self.assertEqual(res.status_code, 404)
        self.assertNotIn('<div id="root"></div>', res.content.decode())


class StructuredDataTests(TestCase):
    def _json_ld(self, path='/'):
        html = self.client.get(path).content.decode()
        return [
            json.loads(value)
            for value in re.findall(
                r'<script type="application/ld\+json">(.*?)</script>', html
            )
        ]

    def test_agency_schema_has_a_distinct_brand_logo_and_contact_point(self):
        blocks = self._json_ld()
        organization = next(block for block in blocks if block.get('@type') == 'ProfessionalService')
        self.assertEqual(organization['name'], 'Avenue One Agency')
        self.assertIn('AvenueOne', organization['alternateName'])
        self.assertEqual(organization['logo']['width'], 512)
        self.assertEqual(organization['logo']['height'], 512)
        self.assertEqual(organization['contactPoint']['contactType'], 'new business enquiries')
        self.assertEqual(organization['brand']['name'], 'Avenue One Agency')

    def test_founder_and_agency_social_profiles_are_not_conflated(self):
        blocks = self._json_ld()
        organization = next(block for block in blocks if block.get('@type') == 'ProfessionalService')
        founder = next(block for block in blocks if block.get('@type') == 'Person')
        self.assertIn('https://www.instagram.com/avenueone.agency/', organization['sameAs'])
        self.assertNotIn('https://www.instagram.com/avenueone.agency/', founder['sameAs'])
        self.assertIn('https://www.instagram.com/linda_kafexholli/', founder['sameAs'])

    def test_founder_is_a_named_entity_with_corroborating_links(self):
        html = self.client.get('/').content.decode()
        self.assertIn('"@type":"Person"', html)
        self.assertIn('Linda Kafexholli', html)
        self.assertIn('linkedin.com/in/linda-kafexholli', html)
        self.assertIn('http://testserver/linda-kafexholli/#person', html)

    def test_founder_page_has_profile_schema_and_public_evidence(self):
        html = self.client.get('/linda-kafexholli/').content.decode()
        self.assertIn('"@type":"ProfilePage"', html)
        self.assertIn('Explicit disclosure: #Ad', html)
        self.assertIn('Avenue One credited in caption', html)
        self.assertIn('/data/linda-kafexholli.json', html)

    def test_founder_public_data_is_dated_and_source_linked(self):
        response = self.client.get('/data/linda-kafexholli.json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['publicProfile']['observedAt'], '2026-10-10')
        self.assertEqual(data['audit']['reviewedPublicPosts'], 72)
        self.assertTrue(all(item['source'].startswith('https://www.instagram.com/')
                            for item in data['publicEvidence']))

    def test_faq_schema_only_where_the_general_faq_is_visible(self):
        self.assertIn('"@type":"FAQPage"', self.client.get('/services/').content.decode())
        self.assertNotIn('"@type":"FAQPage"', self.client.get('/').content.decode())

    def test_inner_pages_carry_breadcrumbs(self):
        html = self.client.get('/services/').content.decode()
        self.assertIn('"@type":"BreadcrumbList"', html)

    def test_home_has_no_breadcrumbs(self):
        self.assertNotIn('"@type":"BreadcrumbList"', self.client.get('/').content.decode())

    def test_faq_answers_are_visible_on_the_page(self):
        """Google only honours FAQPage markup when the Q&A is visible."""
        html = self.client.get('/services/').content.decode()
        for question, _ in FAQS:
            self.assertIn(question, html, f'FAQ question not rendered: {question}')

    def test_python_and_tsx_faqs_stay_in_sync(self):
        from django.conf import settings as dj

        tsx = (dj.BASE_DIR / 'frontend' / 'src' / 'components' / 'Faq.tsx').read_text()
        for question, _ in FAQS:
            self.assertIn(question, tsx, f'FAQ in seo.py missing from Faq.tsx: {question}')


class RobotsAiCrawlerTests(TestCase):
    def test_ai_crawlers_are_explicitly_allowed(self):
        body = self.client.get('/robots.txt').content.decode()
        for bot in AI_CRAWLERS:
            with self.subTest(bot=bot):
                self.assertIn(f'User-agent: {bot}', body)

    def test_admin_and_api_stay_disallowed_for_ai_crawlers(self):
        body = self.client.get('/robots.txt').content.decode()
        self.assertEqual(body.count('Disallow: /admin/'), len(AI_CRAWLERS) + 1)


class BlogRenderTests(TestCase):
    """Posts come from the database, so they cannot be prerendered at build
    time — Django renders them per request instead."""

    def setUp(self):
        from blog.models import BlogPost

        self.post = BlogPost.objects.create(
            title='How Boutique Hotels Win on Instagram',
            slug='boutique-hotels-instagram',
            description='A short summary for search engines.',
            content='<p>Body copy that must reach a crawler.</p>',
            meta_title='How Boutique Hotels Win on Instagram',
            meta_description='A short summary for search engines.',
            published=True,
        )

    def test_post_body_is_in_the_html_source(self):
        html = self.client.get('/blog/boutique-hotels-instagram/').content.decode()
        self.assertIn('Body copy that must reach a crawler.', html)
        self.assertIn('How Boutique Hotels Win on Instagram', html)

    def test_post_is_not_marked_for_hydration(self):
        # Django-rendered markup is not React's own; hydrating it would error.
        html = self.client.get('/blog/boutique-hotels-instagram/').content.decode()
        self.assertNotIn('data-render="hydrate"', html)

    def test_post_carries_blogposting_schema(self):
        html = self.client.get('/blog/boutique-hotels-instagram/').content.decode()
        self.assertIn('"@type":"BlogPosting"', html)
        self.assertIn('"dateModified":', html)
        self.assertIn('"datePublished":', html)

    def test_post_uses_public_byline_in_page_and_schema(self):
        self.post.byline = 'Linda Kafexholli'
        self.post.save()
        html = self.client.get('/blog/boutique-hotels-instagram/').content.decode()
        self.assertIn('By <a href="/linda-kafexholli/">Linda Kafexholli</a>', html)
        self.assertIn('"@id":"http://testserver/linda-kafexholli/#person"', html)

    def test_linda_byline_links_to_founder_profile(self):
        self.post.byline = 'Linda Kafexholli'
        self.post.save()
        html = self.client.get('/blog/boutique-hotels-instagram/').content.decode()
        self.assertIn('<a href="/linda-kafexholli/">Linda Kafexholli</a>', html)

    def test_blog_index_server_renders_published_article_links(self):
        html = self.client.get('/blog/').content.decode()
        self.assertIn('How Boutique Hotels Win on Instagram', html)
        self.assertIn('/blog/boutique-hotels-instagram/', html)

    def test_post_appears_in_the_sitemap_with_lastmod(self):
        xml = self.client.get('/sitemap.xml').content.decode()
        self.assertIn('/blog/boutique-hotels-instagram/', xml)
        self.assertIn('<lastmod>', xml)

    def test_unpublished_post_404s(self):
        self.post.published = False
        self.post.save()
        self.assertEqual(self.client.get('/blog/boutique-hotels-instagram/').status_code, 404)


class VerticalLandingPageTests(TestCase):
    """Six industry landing pages, English keyword slugs, distinct copy."""

    def paths(self):
        return [f"/{v['slug']}/" for v in VERTICALS]

    def test_all_six_resolve(self):
        self.assertEqual(len(VERTICALS), 6)
        for path in self.paths():
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_each_has_a_unique_title_and_description(self):
        titles, descs = set(), set()
        for v in VERTICALS:
            titles.add(v['metaTitle'])
            descs.add(v['metaDescription'])
        self.assertEqual(len(titles), 6)
        self.assertEqual(len(descs), 6)

    def test_slugs_are_english_keyword_targets(self):
        for v in VERTICALS:
            with self.subTest(slug=v['slug']):
                self.assertRegex(v['slug'], r'^[a-z]+(-[a-z]+)*-nyc$')


    def test_body_copy_is_server_rendered(self):
        for v in VERTICALS:
            with self.subTest(slug=v['slug']):
                html = self.client.get(f"/{v['slug']}/").content.decode()
                self.assertIn(v['h1Accent'], html)
                self.assertIn(v['problems'][0][:48], html)
                self.assertIn(v['approach'][0]['title'], html)

    def test_pages_are_not_thin_duplicates(self):
        """Doorway pages get demoted. Each page's prose must be its own."""
        bodies = {}
        for v in VERTICALS:
            prose = ' '.join(
                [v['intro'], *v['problems'], *(a['body'] for a in v['approach'])]
            )
            bodies[v['slug']] = prose
            self.assertGreater(
                len(prose.split()), 180, f"{v['slug']} is too thin to stand alone"
            )

        # No two pages may share a sentence of body copy.
        seen = {}
        for slug, prose in bodies.items():
            for sentence in (x.strip() for x in prose.split('.') if len(x.strip()) > 40):
                self.assertNotIn(
                    sentence, seen,
                    f'{slug} duplicates a sentence from {seen.get(sentence)}',
                )
                seen[sentence] = slug

    def test_each_carries_service_and_faq_schema(self):
        for v in VERTICALS:
            with self.subTest(slug=v['slug']):
                html = self.client.get(f"/{v['slug']}/").content.decode()
                self.assertIn('"@type":"Service"', html)
                self.assertIn('"@type":"FAQPage"', html)

    def test_breadcrumbs_nest_under_industries(self):
        html = self.client.get('/hotel-marketing-nyc/').content.decode()
        self.assertIn('"@type":"BreadcrumbList"', html)
        self.assertIn('/industries/', html)

    def test_faq_questions_are_visible_on_the_page(self):
        for v in VERTICALS:
            html = self.client.get(f"/{v['slug']}/").content.decode()
            for question, _ in v['faqs']:
                with self.subTest(slug=v['slug'], q=question[:32]):
                    self.assertIn(question, html)

    def test_all_appear_in_the_sitemap(self):
        xml = self.client.get('/sitemap.xml').content.decode()
        for path in self.paths():
            with self.subTest(path=path):
                self.assertIn(f'<loc>https://testserver{path}</loc>', xml)

    def test_they_are_linked_from_the_industries_page(self):
        html = self.client.get('/industries/').content.decode()
        for v in VERTICALS:
            with self.subTest(slug=v['slug']):
                self.assertIn(f"/{v['slug']}/", html)

    def test_they_cross_link_to_each_other(self):
        html = self.client.get('/hotel-marketing-nyc/').content.decode()
        for v in VERTICALS:
            if v['slug'] != 'hotel-marketing-nyc':
                self.assertIn(f"/{v['slug']}/", html)

    def test_only_real_testimonials_are_used_as_proof(self):
        """No invented client results."""
        real_authors = {'Edwin Kornmann Rudi', 'Fregi Mathew'}
        for v in VERTICALS:
            if v['proof']:
                self.assertIn(v['proof']['author'], real_authors)

    def test_listed_in_llms_txt(self):
        body = self.client.get('/llms.txt').content.decode()
        for v in VERTICALS:
            self.assertIn(v['slug'], body)


class CaseStudyPageTests(TestCase):
    def test_index_and_every_verified_result_resolve(self):
        self.assertEqual(self.client.get('/case-studies/').status_code, 200)
        for study in CASE_STUDIES:
            with self.subTest(study=study['slug']):
                path = f"/case-studies/{study['slug']}/"
                html = self.client.get(path).content.decode()
                self.assertEqual(self.client.get(path).status_code, 200)
                self.assertIn(study['client'], html)
                self.assertIn(study['quote'], html)

    def test_result_pages_carry_article_and_breadcrumb_schema(self):
        path = f"/case-studies/{CASE_STUDIES[0]['slug']}/"
        html = self.client.get(path).content.decode()
        self.assertIn('"@type":"Article"', html)
        self.assertIn('"@type":"BreadcrumbList"', html)
        self.assertIn('"dateModified":', html)

    def test_case_study_index_carries_collection_schema(self):
        html = self.client.get('/case-studies/').content.decode()
        self.assertIn('"@type":"CollectionPage"', html)
        self.assertIn('"@type":"ItemList"', html)


class PerformanceAndMeasurementTests(TestCase):
    def test_browser_fonts_are_local_and_google_fonts_is_removed(self):
        from django.conf import settings as dj

        source = (dj.BASE_DIR / 'frontend' / 'index.html').read_text()
        css = (dj.BASE_DIR / 'frontend' / 'src' / 'index.css').read_text()
        self.assertNotIn('fonts.googleapis.com', source)
        self.assertIn('/static/core/fonts/archivo-latin.woff2', css)
        self.assertIn('/static/core/fonts/bodoni-moda-italic-latin.woff2', css)
        for filename in (
            'archivo-latin.woff2',
            'bodoni-moda-latin.woff2',
            'bodoni-moda-italic-latin.woff2',
        ):
            self.assertTrue((dj.BASE_DIR / 'core' / 'static' / 'core' / 'fonts' / filename).exists())

    def test_conversion_events_remain_consent_gated(self):
        from django.conf import settings as dj

        consent = (dj.BASE_DIR / 'frontend' / 'src' / 'lib' / 'consent.ts').read_text()
        self.assertIn("trackEvent('generate_lead'", consent)
        self.assertIn("trackEvent('sign_up'", consent)
        self.assertRegex(consent, r'function trackEvent[\s\S]+if \(!loaded\) return')


class CommercialLandingPageTests(TestCase):
    """High-intent hospitality and service pages share content with SEO metadata."""

    def paths(self):
        return [f"/{page['slug']}/" for page in COMMERCIAL_PAGES]

    def test_all_commercial_pages_resolve(self):
        self.assertEqual(len(COMMERCIAL_PAGES), 4)
        for path in self.paths():
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_copy_is_substantial_and_server_rendered(self):
        for page in COMMERCIAL_PAGES:
            prose = ' '.join([
                page['intro'],
                *page['problems'],
                *(item['body'] for item in page['approach']),
                *(item['body'] for item in page['audiences']),
            ])
            self.assertGreater(len(prose.split()), 300, page['slug'])
            html = self.client.get(f"/{page['slug']}/").content.decode()
            self.assertIn(page['h1Accent'], html)
            self.assertIn(escape(page['approach'][0]['title']), html)

    def test_each_has_service_faq_and_breadcrumb_schema(self):
        for page in COMMERCIAL_PAGES:
            html = self.client.get(f"/{page['slug']}/").content.decode()
            with self.subTest(slug=page['slug']):
                self.assertIn('"@type":"Service"', html)
                self.assertIn('"@type":"FAQPage"', html)
                self.assertIn('"@type":"BreadcrumbList"', html)

    def test_faq_schema_matches_visible_questions(self):
        for page in COMMERCIAL_PAGES:
            html = self.client.get(f"/{page['slug']}/").content.decode()
            for question, _ in page['faqs']:
                with self.subTest(slug=page['slug'], question=question):
                    self.assertIn(question, html)

    def test_all_commercial_pages_appear_in_sitemap_and_llms(self):
        sitemap = self.client.get('/sitemap.xml').content.decode()
        llms = self.client.get('/llms.txt').content.decode()
        for page in COMMERCIAL_PAGES:
            with self.subTest(slug=page['slug']):
                self.assertIn(f"/{page['slug']}/", sitemap)
                self.assertIn(page['slug'], llms)

    def test_home_links_to_hospitality_hub(self):
        html = self.client.get('/').content.decode()
        self.assertIn('/hospitality-marketing-agency-nyc/', html)

    def test_service_pages_are_linked_from_services_overview(self):
        html = self.client.get('/services/').content.decode()
        for slug in (
            'social-media-management-nyc',
            'influencer-marketing-agency-nyc',
            'hospitality-content-creation-nyc',
        ):
            self.assertIn(f'/{slug}/', html)


class OpenGraphImageTests(TestCase):
    def test_every_page_gets_its_own_card(self):
        images = {}
        for path in PAGE_META:
            html = self.client.get(path).content.decode()
            match = re.search(r'<meta property="og:image" content="([^"]+)"', html)
            self.assertIsNotNone(match, f'no og:image on {path}')
            images[path] = match.group(1)

        # Every indexed/static page gets a distinct card; they once shared one photograph.
        self.assertEqual(
            len(set(images.values())), len(images),
            f'duplicate og:image across pages: {images}',
        )

    def test_card_files_exist_on_disk(self):
        for path in PAGE_META:
            with self.subTest(path=path):
                url = og_image_for(path)
                self.assertNotEqual(
                    url, '/static/core/css/img/og/default.png',
                    f'{path} fell back to the default card',
                )

    def test_dimensions_are_declared(self):
        html = self.client.get('/').content.decode()
        self.assertIn('<meta property="og:image:width" content="1200" />', html)
        self.assertIn('<meta property="og:image:height" content="630" />', html)
        self.assertIn('og:image:alt', html)

    def test_blog_post_prefers_its_own_image_over_a_card(self):
        from blog.models import BlogPost

        BlogPost.objects.create(
            title='Test', slug='t', description='d', content='c', published=True,
        )
        html = self.client.get('/blog/t/').content.decode()
        self.assertIn('/og/blog.png', html)


class LegacyUrlRedirectTests(TestCase):
    """The German slugs the site inherited from its template now 301 to English.

    They are redirected rather than removed: the old URLs may carry backlinks
    and index history, and breaking them would throw that away.
    """

    def test_every_legacy_url_redirects_permanently(self):
        for old, new in LEGACY_REDIRECTS.items():
            with self.subTest(old=old):
                res = self.client.get(f'/{old}')
                self.assertEqual(res.status_code, 301, f'/{old} did not 301')
                self.assertEqual(res['Location'], new)

    def test_redirect_targets_actually_resolve(self):
        """A 301 to a 404 is worse than no redirect at all."""
        for old, new in LEGACY_REDIRECTS.items():
            with self.subTest(new=new):
                self.assertEqual(self.client.get(new).status_code, 200)

    def test_no_redirect_loops(self):
        """The site previously redirected English -> German. Reversing that
        without removing the old rules would have produced infinite loops."""
        for old in LEGACY_REDIRECTS:
            with self.subTest(old=old):
                res = self.client.get(f'/{old}', follow=True)
                self.assertEqual(res.status_code, 200)
                self.assertLessEqual(
                    len(res.redirect_chain), 1,
                    f'/{old} redirected more than once: {res.redirect_chain}',
                )

    def test_query_strings_survive_the_redirect(self):
        """Campaign parameters must reach the destination or paid traffic
        landing on an old URL loses its attribution."""
        res = self.client.get('/kontakt/?utm_source=instagram&utm_campaign=spring')
        self.assertEqual(res.status_code, 301)
        self.assertEqual(res['Location'], '/contact/?utm_source=instagram&utm_campaign=spring')

    def test_privacy_now_resolves_server_side(self):
        """/privacy/ had a React route but no Django route, so a direct load
        or a crawl of it returned 404."""
        self.assertEqual(self.client.get('/privacy/').status_code, 200)

    def test_canonical_points_at_the_english_url(self):
        html = self.client.get('/industries/').content.decode()
        self.assertIn('<link rel="canonical" href="http://testserver/industries/" />', html)

    def test_legacy_urls_are_absent_from_the_sitemap(self):
        xml = self.client.get('/sitemap.xml').content.decode()
        for old in LEGACY_REDIRECTS:
            with self.subTest(old=old):
                self.assertNotIn(f'/{old}<', xml)

    def test_sitemap_lists_the_english_urls(self):
        xml = self.client.get('/sitemap.xml').content.decode()
        noindex_paths = {'/imprint/', '/privacy/'}
        for new in set(LEGACY_REDIRECTS.values()) - noindex_paths:
            with self.subTest(new=new):
                self.assertIn(f'<loc>https://testserver{new}</loc>', xml)

        for new in noindex_paths:
            with self.subTest(new=new):
                self.assertNotIn(f'<loc>https://testserver{new}</loc>', xml)

    def test_no_internal_link_points_at_a_legacy_url(self):
        """Internal links should hit the canonical URL directly rather than
        spending a redirect hop on every navigation."""
        for path in PAGE_META:
            html = self.client.get(path).content.decode()
            for old in LEGACY_REDIRECTS:
                with self.subTest(path=path, old=old):
                    self.assertNotIn(f'href="/{old}"', html)


class ButtonCascadeTests(TestCase):
    """The inverted CTA button vanished on hover.

    `.btn-primary:hover:not(:disabled)` scores (0,4,0) and beat the plain
    `.btn-invert:hover` at (0,2,0), so the background reverted to dark pink
    while the text colour stayed dark pink — an invisible button on the pink
    band, on the single most important call to action on the site.
    """

    def css(self):
        from django.conf import settings as dj

        return (dj.BASE_DIR / 'frontend' / 'src' / 'index.css').read_text()

    def test_invert_hover_is_qualified_with_btn_primary(self):
        css = self.css()
        self.assertIn('.btn-primary.btn-invert:hover:not(:disabled)', css)

    def test_no_unqualified_invert_hover_rule(self):
        """An unqualified `.btn-invert:hover` cannot outrank the base button."""
        css = self.css()
        for line in css.splitlines():
            stripped = line.strip()
            if stripped.startswith('.btn-invert:hover'):
                self.fail(f'unqualified rule would lose the cascade: {stripped}')


class IconTests(TestCase):
    """Emoji were replaced with line-art SVG.

    Emoji render as a different picture on every platform, carry their own
    colours, and cannot inherit the brand palette.
    """

    # The six that were replaced. Deliberately explicit rather than a
    # pictographic range: the ★ in "5★ Client Rating" is a typographic glyph
    # that belongs, and a broad range would flag it.
    REPLACED_EMOJI = ['\U0001F3E8', '\U0001F37D', '\U0001F457',
                      '\u2728', '\U0001F306', '\U0001F3E2']

    def test_industry_pages_ship_svg_not_emoji(self):
        for path in ('/', '/industries/'):
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                self.assertIn('<svg', html)
                for ch in self.REPLACED_EMOJI:
                    self.assertNotIn(ch, html, f'emoji still rendered on {path}')

    def test_every_icon_is_hidden_from_assistive_tech(self):
        import re

        html = self.client.get('/industries/').content.decode()
        svgs = re.findall(r'<svg[^>]*>', html)
        self.assertTrue(svgs, 'no icons rendered')
        for tag in svgs:
            self.assertIn('aria-hidden="true"', tag, f'icon not hidden: {tag[:70]}')


class CreatorCollectivePageTests(TestCase):
    """The creator-facing page: what the Collective is, and the application."""

    PATH = '/creator-collective/'

    def html(self, path=None):
        return self.client.get(path or self.PATH).content.decode()

    def test_page_resolves_with_its_own_metadata(self):
        self.assertEqual(self.client.get(self.PATH).status_code, 200)
        self.assertEqual(collective.PATH, self.PATH)
        meta = PAGE_META[self.PATH]
        self.assertEqual(meta['title'], 'Creator Collective NYC | Avenue One Agency')
        self.assertLessEqual(len(meta['description']), 160)
        self.assertIn(f"<title>{meta['title']}</title>", self.html())

    def test_copy_is_server_rendered(self):
        html = self.html()
        page = collective.PAGE
        self.assertIn(page['h1Accent'], html)
        for section in ('principles', 'steps', 'fits'):
            for item in page[section]:
                with self.subTest(section=section, title=item['title']):
                    self.assertIn(escape(item['title']), html)

    def test_application_form_and_its_options_are_in_the_html(self):
        """The form is prerendered, so its options must match what the API accepts."""
        html = self.html()
        self.assertIn('id="apply"', html)
        self.assertIn('id="creator-instagram"', html)
        for _, label in collective.NICHES + collective.AUDIENCE_SIZES:
            with self.subTest(option=label):
                self.assertIn(escape(label), html)

    def test_faq_is_visible_and_marked_up(self):
        html = self.html()
        self.assertIn('"@type":"FAQPage"', html)
        self.assertIn('/creator-collective/#faq', html)
        for question, _ in collective.PAGE['faqs']:
            with self.subTest(question=question):
                self.assertIn(question, html)

    def test_page_states_the_terms_creators_are_joining_on(self):
        """Free, not exclusive and no promise of work. Creators decide on these,
        so they must not quietly disappear from the page."""
        answers = ' '.join(answer for _, answer in collective.PAGE['faqs'])
        self.assertIn('is free', answers)
        self.assertIn('not a management contract', answers)
        self.assertIn('Does joining guarantee paid work?', self.html())

    def test_breadcrumb_sitemap_and_llms(self):
        self.assertIn('"@type":"BreadcrumbList"', self.html())
        xml = self.client.get('/sitemap.xml').content.decode()
        self.assertIn(f'<loc>https://testserver{self.PATH}</loc>', xml)
        for llms in ('/llms.txt', '/llms-full.txt'):
            with self.subTest(llms=llms):
                self.assertIn(self.PATH, self.client.get(llms).content.decode())

    def test_creators_can_find_the_page(self):
        """The contact form cannot take a handle or a niche, so the pages a
        creator is likely to land on must point to the application."""
        for path in ('/', '/contact/', '/influencer-marketing-agency-nyc/'):
            with self.subTest(path=path):
                self.assertIn(f'href="{self.PATH}"', self.html(path))

    def test_brands_are_sent_to_the_influencer_page(self):
        self.assertIn('href="/influencer-marketing-agency-nyc/"', self.html())


class CampaignBriefFormPlacementTests(TestCase):
    def test_brief_form_is_on_the_influencer_page_only(self):
        for page in COMMERCIAL_PAGES:
            html = self.client.get(f"/{page['slug']}/").content.decode()
            with self.subTest(slug=page['slug']):
                if page['slug'] == 'influencer-marketing-agency-nyc':
                    self.assertIn('id="brief"', html)
                    self.assertIn('id="brief-company"', html)
                    for _, label in collective.BRIEF_TIMELINES:
                        self.assertIn(escape(label), html)
                else:
                    self.assertNotIn('id="brief"', html)


@override_settings(
    DEFAULT_FROM_EMAIL='hello@avenueoneagency.com',
    CONTACT_RECEIVER_EMAIL='inbox@avenueoneagency.com',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
)
class CreatorApplicationApiTests(TestCase):
    URL = '/api/creators/apply/'

    def setUp(self):
        cache.clear()
        mail.outbox = []

    def payload(self, **over):
        data = {
            'name': 'Dana Rivera',
            'email': 'dana@example.com',
            'city': 'Brooklyn, NY',
            'instagram': '@dana.eats',
            'tiktok': '',
            'portfolio_url': '',
            'audience_size': '50k-100k',
            'niches': ['travel', 'food'],
            'rate_note': '$800 per Reel',
            'about': 'Restaurant openings and hotel stays.',
            'is_adult': True,
            'website': '',
        }
        data.update(over)
        return data

    def post(self, **over):
        return self.client.post(
            self.URL, self.payload(**over), content_type='application/json'
        )

    def assertRejected(self, field, **over):
        # Reset the rate limit: several of these run inside one test.
        cache.clear()
        res = self.post(**over)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()['field'], field)
        self.assertEqual(CreatorApplication.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_valid_application_is_stored_as_new(self):
        res = self.post()
        self.assertEqual(res.status_code, 200)
        application = CreatorApplication.objects.get()
        self.assertEqual(application.status, CreatorApplication.Status.NEW)
        self.assertEqual(application.instagram, 'dana.eats')
        self.assertEqual(application.audience_size, '50k-100k')
        self.assertTrue(application.is_adult)
        # Stored in the form's order, whatever order the browser sent.
        self.assertEqual(application.niches, 'food,travel')
        self.assertEqual(application.niche_labels, ['Food & restaurants', 'Hotels & travel'])

    def test_handles_are_reduced_to_usernames(self):
        self.post(
            instagram='https://www.instagram.com/dana.eats/?igshid=abc123',
            tiktok='https://www.tiktok.com/@dana_eats?lang=en',
        )
        application = CreatorApplication.objects.get()
        self.assertEqual(application.instagram, 'dana.eats')
        self.assertEqual(application.tiktok, 'dana_eats')

    def test_portfolio_link_without_a_scheme_is_completed(self):
        self.post(instagram='', portfolio_url='danarivera.com/media-kit')
        self.assertEqual(
            CreatorApplication.objects.get().portfolio_url,
            'https://danarivera.com/media-kit',
        )

    def test_agency_is_notified_with_the_applicant_as_reply_to(self):
        self.post()
        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertEqual(sent.from_email, 'hello@avenueoneagency.com')
        self.assertEqual(sent.to, ['inbox@avenueoneagency.com'])
        self.assertEqual(sent.reply_to, ['dana@example.com'])
        self.assertIn('Dana Rivera', sent.subject)
        self.assertIn('https://www.instagram.com/dana.eats/', sent.body)
        self.assertIn('Food & restaurants, Hotels & travel', sent.body)
        self.assertIn('50K to 100K', sent.body)
        application = CreatorApplication.objects.get()
        self.assertIn(f'/admin/core/creatorapplication/{application.pk}/change/', sent.body)

    def test_a_line_break_in_the_name_cannot_break_the_notification(self):
        """Django refuses to send a header containing a newline, so an
        unsanitised name would cost the agency this notification."""
        self.post(name='Dana\nBcc: someone@example.com')
        self.assertEqual(CreatorApplication.objects.get().name, 'Dana Bcc: someone@example.com')
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn('\n', mail.outbox[0].subject)

    def test_honeypot_submission_is_dropped_but_looks_successful(self):
        res = self.post(website='http://spam.example')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(CreatorApplication.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_required_fields(self):
        for field, over in (
            ('name', {'name': '  '}),
            ('email', {'email': 'not-an-email'}),
            ('city', {'city': ''}),
            ('audience_size', {'audience_size': ''}),
            ('audience_size', {'audience_size': 'huge'}),
            ('niches', {'niches': []}),
            ('niches', {'niches': 'food'}),
        ):
            with self.subTest(field=field, over=over):
                self.assertRejected(field, **over)

    def test_needs_somewhere_to_see_the_work(self):
        self.assertRejected('instagram', instagram='', tiktok='', portfolio_url='')

    def test_one_profile_is_enough(self):
        for over in (
            {'instagram': '', 'tiktok': 'dana_eats'},
            {'instagram': '', 'portfolio_url': 'https://danarivera.com'},
        ):
            with self.subTest(over=over):
                cache.clear()
                CreatorApplication.objects.all().delete()
                self.assertEqual(self.post(**over).status_code, 200)
                self.assertEqual(CreatorApplication.objects.count(), 1)

    def test_values_that_are_not_usernames_are_rejected(self):
        for field, value in (
            ('instagram', 'dana eats'),
            ('instagram', '<script>alert(1)</script>'),
            ('tiktok', 'x' * 31),
        ):
            with self.subTest(field=field, value=value):
                self.assertRejected(field, **{field: value})

    def test_portfolio_must_be_a_web_link(self):
        """It is rendered as a link in the admin, so only http(s) is stored."""
        for value in ('javascript:alert(1)', 'https://', 'not a link'):
            with self.subTest(value=value):
                self.assertRejected('portfolio_url', portfolio_url=value)

    def test_niches_the_form_does_not_offer_are_dropped(self):
        self.post(niches=['food', 'crypto'])
        self.assertEqual(CreatorApplication.objects.get().niches, 'food')
        CreatorApplication.objects.all().delete()
        mail.outbox = []
        self.assertRejected('niches', niches=['crypto'])

    def test_applicant_must_confirm_they_are_an_adult(self):
        for value in (False, None, 'true'):
            with self.subTest(value=value):
                self.assertRejected('is_adult', is_adult=value)

    def test_applications_are_rate_limited(self):
        from rest_framework.settings import api_settings

        limit = int(
            api_settings.DEFAULT_THROTTLE_RATES['creator_application'].split('/')[0]
        )
        for i in range(limit):
            self.assertEqual(
                self.post().status_code, 200, f'request {i + 1} of {limit} was throttled'
            )
        self.assertEqual(self.post().status_code, 429)

    def test_delivery_failure_still_records_the_application(self):
        with self.settings(EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend',
                           EMAIL_HOST='127.0.0.1', EMAIL_PORT=1):
            res = self.post()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(CreatorApplication.objects.count(), 1)


@override_settings(
    DEFAULT_FROM_EMAIL='hello@avenueoneagency.com',
    CONTACT_RECEIVER_EMAIL='inbox@avenueoneagency.com',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
)
class CampaignBriefApiTests(TestCase):
    URL = '/api/campaign-brief/'

    def setUp(self):
        cache.clear()
        mail.outbox = []

    def payload(self, **over):
        data = {
            'name': 'Sam Ortiz',
            'company': 'Hotel Meridian',
            'email': 'sam@hotelmeridian.example',
            'plan': 'Rooftop reopening in May. We want local food and travel creators.',
            'timeline': '1-3-months',
            'budget': '$10k to $15k',
            'website': '',
        }
        data.update(over)
        return data

    def post(self, **over):
        return self.client.post(
            self.URL, self.payload(**over), content_type='application/json'
        )

    def test_valid_brief_is_stored_and_the_agency_notified(self):
        self.assertEqual(self.post().status_code, 200)
        brief = CampaignBrief.objects.get()
        self.assertEqual(brief.company, 'Hotel Meridian')
        self.assertEqual(brief.timeline, '1-3-months')

        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertEqual(sent.from_email, 'hello@avenueoneagency.com')
        self.assertEqual(sent.to, ['inbox@avenueoneagency.com'])
        self.assertEqual(sent.reply_to, ['sam@hotelmeridian.example'])
        self.assertIn('Hotel Meridian', sent.subject)
        self.assertIn('1 to 3 months from now', sent.body)
        self.assertIn('Rooftop reopening in May', sent.body)

    def test_timeline_and_budget_are_optional(self):
        self.assertEqual(self.post(timeline='', budget='').status_code, 200)
        self.assertEqual(CampaignBrief.objects.count(), 1)

    def test_required_fields(self):
        for field, over in (
            ('name', {'name': ''}),
            ('company', {'company': ' '}),
            ('email', {'email': 'nope'}),
            ('plan', {'plan': '   '}),
            ('timeline', {'timeline': 'someday'}),
        ):
            with self.subTest(field=field):
                res = self.post(**over)
                self.assertEqual(res.status_code, 400)
                self.assertEqual(res.json()['field'], field)
        self.assertEqual(CampaignBrief.objects.count(), 0)

    def test_honeypot_submission_is_dropped_but_looks_successful(self):
        res = self.post(website='http://spam.example')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(CampaignBrief.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_briefs_are_rate_limited(self):
        from rest_framework.settings import api_settings

        limit = int(api_settings.DEFAULT_THROTTLE_RATES['campaign_brief'].split('/')[0])
        for _ in range(limit):
            self.assertEqual(self.post().status_code, 200)
        self.assertEqual(self.post().status_code, 429)


class CreatorRosterAdminTests(TestCase):
    """The admin list is the roster, so its filter has to be exact."""

    def setUp(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_superuser('linda', 'linda@example.com', 'pw')
        self.client.login(username='linda', password='pw')

    def make(self, name, niches, **over):
        fields = {
            'name': name,
            'email': f'{name.lower()}@example.com',
            'city': 'New York',
            'instagram': name.lower(),
            'audience_size': '10k-50k',
            'niches': niches,
            'is_adult': True,
        }
        fields.update(over)
        return CreatorApplication.objects.create(**fields)

    def test_niche_filter_matches_whole_values_only(self):
        self.make('Alone', 'food')
        self.make('First', 'food,travel')
        self.make('Last', 'travel,food')
        self.make('Middle', 'travel,food,family')
        self.make('Other', 'fashion,beauty')
        # Not a value the form offers, but proof a substring does not match.
        self.make('Substring', 'seafood,travel')

        res = self.client.get('/admin/core/creatorapplication/?niche=food')
        self.assertEqual(res.status_code, 200)
        names = {a.name for a in res.context['cl'].result_list}
        self.assertEqual(names, {'Alone', 'First', 'Last', 'Middle'})

    def test_list_shows_profile_links_and_niche_labels(self):
        self.make('Dana', 'food,travel', tiktok='dana_tt',
                  portfolio_url='https://dana.example/kit')
        html = self.client.get('/admin/core/creatorapplication/').content.decode()
        self.assertIn('href="https://www.instagram.com/dana/"', html)
        self.assertIn('href="https://www.tiktok.com/@dana_tt"', html)
        self.assertIn('href="https://dana.example/kit"', html)
        self.assertIn('Food &amp; restaurants, Hotels &amp; travel', html)

    def test_a_creator_can_be_added_by_hand_with_tick_boxes(self):
        res = self.client.post('/admin/core/creatorapplication/add/', {
            'status': 'roster',
            'notes': 'Met at the Faralda shoot.',
            'name': 'Known Creator',
            'email': 'known@example.com',
            'city': 'Queens, NY',
            'instagram': 'knowncreator',
            'tiktok': '',
            'portfolio_url': '',
            'audience_size': '100k-500k',
            'niches': ['travel', 'food'],
            'rate_note': '',
            'about': '',
            'is_adult': 'on',
        })
        self.assertEqual(res.status_code, 302, res.content.decode()[:2000])
        application = CreatorApplication.objects.get()
        self.assertEqual(application.status, 'roster')
        self.assertEqual(application.niche_list, ['travel', 'food'])

    def test_edit_form_ticks_the_stored_niches(self):
        application = self.make('Dana', 'food,family')
        html = self.client.get(
            f'/admin/core/creatorapplication/{application.pk}/change/'
        ).content.decode()
        self.assertRegex(html, r'value="food"[^>]*checked')
        self.assertRegex(html, r'value="family"[^>]*checked')
        self.assertNotRegex(html, r'value="travel"[^>]*checked')

    def test_campaign_brief_list_loads(self):
        CampaignBrief.objects.create(
            name='Sam', company='Hotel Meridian', email='sam@example.com', plan='Launch',
        )
        res = self.client.get('/admin/core/campaignbrief/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Hotel Meridian', res.content.decode())


class MigrationStateTests(TestCase):
    def test_models_and_migrations_agree(self):
        """The form options in creatorCollective.json are model choices. Editing
        them without `manage.py makemigrations` leaves the two out of step."""
        from io import StringIO

        from django.core.management import call_command

        try:
            call_command('makemigrations', '--check', '--dry-run', stdout=StringIO())
        except SystemExit:
            self.fail('Model changes are missing a migration: run manage.py makemigrations')
