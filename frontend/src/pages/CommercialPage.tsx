import { Link, useLocation } from 'react-router-dom'
import CampaignBriefForm from '../components/CampaignBriefForm'
import Reveal from '../components/Reveal'
import SectionHead from '../components/SectionHead'
import Testimonials from '../components/Testimonials'
import { COMMERCIAL_PAGE_BY_SLUG } from '../data/commercialPages'
import { COLLECTIVE_PATH } from '../data/creatorCollective'
import NotFoundPage from './NotFoundPage'

export default function CommercialPage() {
  const slug = useLocation().pathname.replace(/^\/|\/$/g, '')
  const page = COMMERCIAL_PAGE_BY_SLUG[slug]

  if (!page) return <NotFoundPage />

  // The influencer page is where a brand asks for creators, so it carries the
  // campaign brief form and the door to the Creator Collective.
  const hasBrief = page.slug === 'influencer-marketing-agency-nyc'

  return (
    <>
      <section className="page-hero">
        <div className="container">
          <nav className="breadcrumb" aria-label="Breadcrumb">
            <Link to="/">Home</Link>
            <span className="breadcrumb-sep" aria-hidden="true">/</span>
            <Link to={page.breadcrumbParent.path}>{page.breadcrumbParent.label}</Link>
            <span className="breadcrumb-sep" aria-hidden="true">/</span>
            <span>{page.eyebrow}</span>
          </nav>
          <h1>
            {page.h1Lead} <span className="pink">{page.h1Accent}</span>.
          </h1>
          <p>{page.intro}</p>
          <div className="hero-actions" style={{ marginTop: '2.5rem' }}>
            <Link to="/contact/" className="btn-primary">Book a Discovery Call ↗</Link>
            {hasBrief && (
              <a href="#brief" className="btn-outline">Send a Campaign Brief ↓</a>
            )}
          </div>
        </div>
      </section>

      <section className="page-section">
        <div className="container">
          <SectionHead label={page.problemLabel} title={page.problemTitle} />
          <Reveal className="problem-list" variant="slide" stagger={110}>
            {page.problems.map((problem, index) => (
              <div className="problem-item" key={problem}>
                <span className="problem-num">{String(index + 1).padStart(2, '0')}</span>
                <p>{problem}</p>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      {page.slug === 'hospitality-marketing-agency-nyc' && (
        <section className="page-section">
          <div className="container">
            <SectionHead label="Client Results" title="Proof from hospitality brands" />
            <Testimonials />
          </div>
        </section>
      )}

      <section className="page-section page-section--dark">
        <div className="container">
          <SectionHead label={page.approachLabel} title={page.approachTitle} />
          <Reveal className="services-grid" variant="slide" stagger={85}>
            {page.approach.map((item, index) => (
              <div className="card-dark" key={item.title}>
                <div className="card-number">{String(index + 1).padStart(2, '0')}</div>
                <h3 className="service-card-title">{item.title}</h3>
                <p>{item.body}</p>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      <section className="page-section">
        <div className="container">
          <SectionHead label="Best Fit" title={page.audienceTitle} />
          <Reveal className="card-grid" stagger={90}>
            {page.audiences.map((audience) => (
              <div className="card-dark" key={audience.title}>
                <h3 className="card-title">{audience.title}</h3>
                <p>{audience.body}</p>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      <section className="page-section page-section--dark">
        <div className="container">
          <SectionHead
            label="Questions"
            title={<>What brands ask<br /><span className="highlight">before we start</span></>}
          />
          <Reveal as="dl" className="faq-list" variant="slide" stagger={70}>
            {page.faqs.map(([question, answer]) => (
              <div className="faq-item" key={question}>
                <dt>{question}</dt>
                <dd>{answer}</dd>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      {hasBrief && (
        <section className="page-section">
          <div className="container form-anchor" id="brief">
            <div className="contact-layout">
              <div className="form-aside">
                <SectionHead
                  label="Campaign Brief"
                  title={<>Tell us what you<br />are <span className="highlight">planning</span></>}
                  lead="Share the brand, the goal and the timing. We reply within 24 hours with how we would cast it."
                />
                <p>
                  Creators are cast from the Avenue One Creator Collective and our wider
                  network, for fit with the audience you want to reach.
                </p>
                <p>
                  Are you a creator?{' '}
                  <Link to={COLLECTIVE_PATH} className="text-link">
                    Join the Creator Collective
                  </Link>
                  .
                </p>
              </div>

              <CampaignBriefForm />
            </div>
          </div>
        </section>
      )}

      <section className={hasBrief ? 'page-section page-section--dark' : 'page-section'}>
        <div className="container">
          <SectionHead label="Explore" title="Related expertise" />
          <Reveal className="vertical-links" stagger={70}>
            {page.related.map((item) => (
              <Link className="vertical-link" to={item.path} key={item.path}>
                <span className="vertical-link__label">{item.label}</span>
                <span className="vertical-link__arrow" aria-hidden="true">↗</span>
              </Link>
            ))}
          </Reveal>
        </div>
      </section>

      <section className="cta-band">
        <div className="container text-center">
          <Reveal variant="mask" className="mask-clip">
            <h2>Ready to turn attention into action?</h2>
          </Reveal>
          <Reveal variant="rise" delay={140}>
            <p>Tell us what the business needs to move. We reply within 24 hours.</p>
          </Reveal>
          <Link to="/contact/" className="btn-primary btn-invert">Start a Conversation ↗</Link>
        </div>
      </section>
    </>
  )
}
