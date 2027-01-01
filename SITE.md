# Avenue One Agency™

NYC-born creative agency. Strategy. Content. Influence. Growth.
Creator-led, built for modern brands.

- **Email:** avenueoneagency@gmail.com
- **Instagram:** [@avenueone.agency](https://www.instagram.com/avenueone.agency/)
- **Location:** New York City, USA

---

## Site Structure

| Path | Page |
|---|---|
| `/` | Home |
| `/about/` | About |
| `/services/` | Services |
| `/industries/` | Industries |
| `/hospitality-marketing-agency-nyc/` | Hospitality marketing hub |
| `/social-media-management-nyc/` | Social media management |
| `/influencer-marketing-agency-nyc/` | Influencer and creator marketing |
| `/hospitality-content-creation-nyc/` | Hospitality content creation |
| `/creator-collective/` | Creator Collective: creators apply to join the roster |
| `/testimonials/` | Testimonials |
| `/blog/` | Blog list |
| `/blog/:slug/` | Blog detail |
| `/contact/` | Contact |
| `/imprint/` | Imprint |
| `/privacy/` | Privacy Policy |

Legacy redirects: `/industries/` → `/industries/`, `/contact/` → `/contact/`, `/privacy/` → `/privacy/`.

---

## Home

**Positioning:** NYC social media for hospitality and lifestyle brands.

Full-service social media & marketing agency helping brands grow with strategy, content & creator partnerships.

**Key stats**
- 1M+ creator audience
- 50+ brands served
- NYC based & global
- 5★ client rating

---

## About

**NYC-Born. Creator-Led. Built for Modern Brands.**

Avenue One™ was founded with one mission: to help brands build iconic identities that resonate with culture and convert in the market. We work with hospitality, fashion, beauty, lifestyle, and F&B brands — crafting moments, elevating identity, and building communities with purpose.

**Founder — Linda Kafexholli**
Global digital creator, marketing strategist, and 1M+ audience builder. Combines creative direction with real-world influence and deep industry expertise across the U.S. and Europe.

- Founded: 2020
- Markets: NYC & EU

---

## Services

1. **Social Media Strategy** — Data-driven strategies that grow audience and deepen engagement.
2. **Content Creation** — Photography, video, and copy tailored for brand voice and platform algorithms.
3. **Influencer Partnerships** — Curated creator collaborations and UGC direction.
4. **Brand Identity & Creative Direction** — Iconic, recognizable brand aesthetics end-to-end.
5. **Campaign Production & Storytelling** — Concept, production, execution, and analysis.
6. **Hospitality & Lifestyle Marketing** — Specialist expertise in hotels, restaurants, F&B, and luxury.
7. **Advertising & Paid Media** — AI-driven targeting across Meta, TikTok, Google, and beyond.
8. **AEO — AI Engine Optimization** — Optimization for ChatGPT, Perplexity, and Google AI Overview.

---

## Industries

- 🏨 **Hospitality & Hotels** — Boutique hotels to luxury chains.
- 🍽 **Restaurants & F&B** — Dining experiences turned into viral moments.
- 👗 **Fashion & Luxury** — Editorial content and influencer strategy.
- ✨ **Beauty & Wellness** — Authentic content and creator partnerships.
- 🌆 **Lifestyle & Culture** — Plugging brands into culture authentically.
- 🏢 **Real Estate & Development** — Premium visual storytelling for residential and commercial brands.

---

## Testimonials

> "Through Avenue One Agency, we were able to streamline our services, increase local visibility and improve customer engagement — increasing booking rate by 25%."
> — **Edwin Kornmann Rudi**, Faralda Crane Hotel

> "Social Media Marketing services provided by Avenue One Agency helped us increase our online presence and customer engagement significantly."
> — **Fregi Mathew**, Chef, Chatti New York

---

## Contact

Tell us about your brand and what you want to achieve. Replies within 24 hours.

- **Email:** avenueoneagency@gmail.com
- **Instagram:** @avenueone.agency
- **Location:** New York City, USA

---

## Creator Collective

The **Avenue One Creator Collective** is the agency's roster of creators. It has two sides, each with its own form:

| Who | Where | Form | Endpoint | Saved as |
|---|---|---|---|---|
| Creators | `/creator-collective/#apply` | Application | `POST /api/creators/apply/` | `CreatorApplication` |
| Brands | `/influencer-marketing-agency-nyc/#brief` | Campaign brief | `POST /api/campaign-brief/` | `CampaignBrief` |

- **The roster is the Django admin.** *Core → Creator applications* filters by status (New, On the roster, On hold, Not a fit), niche and audience size, and the status can be changed from the list. Creators Linda already knows can be added there by hand. *Internal notes* are never shown to anyone else.
- **Every submission emails the agency inbox** (`CONTACT_RECEIVER_EMAIL`) with the sender as reply-to, and is saved even if the email fails. Same spam protection as the contact form: a honeypot field and a per-IP limit (`THROTTLE_CREATOR_APPLICATION`, `THROTTLE_CAMPAIGN_BRIEF`).
- **One file holds the page copy and the form options:** `frontend/src/data/creatorCollective.json`. The page, the form, the API validation, the admin filters and the SEO metadata all read it. The options are also model choices, so after changing niches, audience sizes or timelines run `python manage.py makemigrations` (a test fails if this is forgotten).
- **What the page promises creators, and must keep promising unless the business changes:** joining is free; it is a roster, not exclusive management; fee, deliverables and usage rights are agreed in writing before any work; joining does not guarantee work; applicants are 18 or older. The privacy policy describes what is collected and that a creator's public profile may be shared with a brand running a campaign.
- **Not built yet:** creator or brand logins, profile editing, file uploads, payments. Revisit once the roster and the volume of briefs justify them.

---

## Business Context
This is the website of **Avenue One Agency™** — a **NYC-born, creator-led social media & marketing agency** founded by Linda Kafexholli, serving brands across the U.S. and Europe. The agency specializes in:
1. **Social Media & Content** — strategy, content creation, creator partnerships, UGC direction
2. **Brand Building** — identity, creative direction, campaign production, storytelling
3. **Growth & Performance** — paid media, AEO (AI Engine Optimization), hospitality & lifestyle marketing

Core verticals must be reflected consistently across all SEO touchpoints:
- Meta titles & descriptions (`core/seo.py` — `PAGE_META`, rendered server-side into the React shell)
- Structured data / JSON-LD (ProfessionalService, WebSite, OfferCatalog, BlogPosting — all in `core/seo.py`)
- llms.txt and llms-full.txt (served by `core/views.py`)
- Sitemaps (`core/sitemaps.py` for static pages, `blog/sitemaps.py` for posts)
- Page content (Home, About, Services, Industries, Testimonials pages)

## Conventions
- Backend reads env vars via `os.environ` and refuses to boot in production without them (never hardcode secrets — see `.env.example`)
- CORS configured for frontend dev server on localhost:5173
- REST API lives under /api/ prefix
- Frontend fetches from /api/ endpoints
- SEO is the #1 priority — `core/tests.py` locks this down; always preserve meta tags, structured data, sitemap coverage, and the "NYC creative agency / creator-led / hospitality + lifestyle" positioning in all copy
- NYC geo-targeting is active (geo.region US-NY meta tags, NY address in schemas)
- Bilingual URL conventions: German slugs (/about/, /contact/, /industries/, /imprint/, /privacy/) with legacy English redirects preserved

## Copywriting & Conversion Principles (Straight Line)
The website follows Jordan Belfort's Straight Line Persuasion principles adapted for a creative agency website. All copy, UX, and page structure must reinforce these:

### The Three 10's — every page should move the visitor toward:
1. **Love the service (10/10)** — Position Avenue One's social media, content, and creator-led marketing as the best-in-class solution for modern brands. Lead with results, case studies, and concrete outcomes (audience growth, engagement lifts, booking rates, revenue).
2. **Trust the founder (10/10)** — Establish Linda Kafexholli as an authority: global digital creator with a 1M+ audience, sharp strategist, a force in both the U.S. and European markets. Use credentials, press, client logos, testimonials, and the cross-continental story to build credibility.
3. **Trust the agency (10/10)** — Reinforce professionalism, integrity, and long-term commitment. Portfolio results, transparent process, named client testimonials (Faralda Crane Hotel, Chatti New York), and the "50+ brands served / 5★ rating" social proof do this.

### First Impression (4 seconds)
Within seconds of landing, the visitor must perceive:
- **Enthusiasm** — the site radiates energy and cultural fluency (not hype)
- **Expertise** — editorial-grade design and copy that signals deep creative and strategic knowledge
- **Authority** — positioned as a NYC force shaping hospitality, fashion, and lifestyle brands — not just another freelance creator

### Pain & Urgency (unconscious level)
- Increase awareness of what the prospect is missing without a creator-led strategy (competitors going viral, flat engagement, weak brand identity, wasted ad spend, no cultural resonance)
- Use future pacing: paint a picture of what the brand looks like AFTER working with Avenue One — iconic, culturally plugged-in, converting
- Never manipulate — ethically highlight the cost of staying invisible in a saturated market

### Lower the Buying Threshold
- **Opt-in bribe:** Free brand/social audit or discovery call as the primary CTA across all pages
- **Exit popup (LeadCapture/ExitPopup):** Catch visitors before they leave with a compelling free offer
- Make the first step feel low-risk and easy: "Book a discovery call" not "Hire us now"

### Straight Line Sales Funnel (website flow)
1. **Lead Capture** — Free audit / discovery call opt-in (Home hero, Contact page, exit popup)
2. **Build Trust** — Testimonials, About page founder story, industries served, case studies, blog expertise
3. **Core Offer** — Services page with clear service descriptions and outcomes
4. **Follow-up** — Email nurture sequences, retargeting (future implementation)

### Copy Guidelines
- Every word must be deliberate — move the visitor down the straight line toward the CTA
- Build both logical AND emotional cases (results + vision of an iconic brand)
- Use the intelligence-gathering mindset: the site should answer the visitor's questions before they ask
- Qualify visitors: speak directly to hospitality, fashion, beauty, lifestyle, and F&B brands in NYC & EU, so the right people self-select

## Working Style
- Always share the thinking process. For every decision (architecture, sequencing, technology, design), explain transparently: What are the options? What speaks for/against each? Why is the decision made this way? The user wants to understand the reasoning, not just see the result.
- Work step by step — do not tackle multiple large tasks at once. Complete and validate one task at a time before moving to the next.
