import { Link } from 'react-router-dom'
import CreatorApplicationForm from '../components/CreatorApplicationForm'
import Reveal from '../components/Reveal'
import SectionHead from '../components/SectionHead'
import { COLLECTIVE_PAGE as page } from '../data/creatorCollective'

/**
 * The creator-facing side of the agency.
 *
 * Every other page on the site speaks to a brand. Creators who wanted to work
 * with Avenue One had only the general contact form, which asks for a name and
 * a message and captures nothing a casting decision needs. This page explains
 * what the Collective is and is not, then takes a structured application.
 *
 * The copy lives in creatorCollective.json because Django reads the same file
 * for the page's metadata and FAQ structured data.
 */
export default function CreatorCollectivePage() {
  return (
    <>
      <section className="page-hero">
        <div className="container">
          <nav className="breadcrumb" aria-label="Breadcrumb">
            <Link to="/">Home</Link>
            <span className="breadcrumb-sep" aria-hidden="true">/</span>
            <span>{page.eyebrow}</span>
          </nav>
          <h1>
            {page.h1Lead} <span className="pink">{page.h1Accent}</span>.
          </h1>
          <p>{page.intro}</p>
          <div className="hero-actions" style={{ marginTop: '2.5rem' }}>
            <a href="#apply" className="btn-primary">Apply to Join ↓</a>
            <Link to="/influencer-marketing-agency-nyc/" className="btn-outline">
              For Brands ↗
            </Link>
          </div>
        </div>
      </section>

      <section className="page-section">
        <div className="container">
          <SectionHead label={page.principlesLabel} title={page.principlesTitle} />
          <Reveal className="card-grid" stagger={90}>
            {page.principles.map((item) => (
              <div className="card-dark" key={item.title}>
                <h3 className="card-title">{item.title}</h3>
                <p>{item.body}</p>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      <section className="page-section page-section--dark">
        <div className="container">
          <SectionHead label={page.stepsLabel} title={page.stepsTitle} />
          <Reveal className="services-grid" variant="slide" stagger={85}>
            {page.steps.map((item, index) => (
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
          <SectionHead label="Who It Is For" title={page.fitsTitle} />
          <Reveal className="card-grid" stagger={90}>
            {page.fits.map((item) => (
              <div className="card-dark" key={item.title}>
                <h3 className="card-title">{item.title}</h3>
                <p>{item.body}</p>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      <section className="page-section page-section--dark">
        {/* The anchor sits on the container, below the section's top padding,
            so "Apply" lands on the heading rather than on empty space. */}
        <div className="container form-anchor" id="apply">
          <div className="contact-layout">
            <div className="form-aside">
              <SectionHead
                label="Apply"
                title={<>Tell us what<br />you <span className="highlight">make</span></>}
                lead="Have your handles or a portfolio link to hand, and a rough idea of what you charge if you would like to share it."
              />
              <dl className="info-list">
                <div>
                  <dt>Cost</dt>
                  <dd>Free to join</dd>
                </div>
                <div>
                  <dt>Commitment</dt>
                  <dd>Not exclusive. Decline any brief.</dd>
                </div>
                <div>
                  <dt>Questions</dt>
                  <dd>
                    <a href="mailto:avenueoneagency@gmail.com" className="text-link">
                      avenueoneagency@gmail.com
                    </a>
                  </dd>
                </div>
              </dl>
            </div>

            <CreatorApplicationForm />
          </div>
        </div>
      </section>

      <section className="page-section">
        <div className="container">
          <SectionHead
            label="Questions"
            title={<>What creators ask<br /><span className="highlight">before applying</span></>}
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

      <section className="cta-band">
        <div className="container text-center">
          <Reveal variant="mask" className="mask-clip">
            <h2>Looking for creators instead?</h2>
          </Reveal>
          <Reveal variant="rise" delay={140}>
            <p>
              See how we cast, brief and manage creator campaigns for hospitality and
              lifestyle brands.
            </p>
          </Reveal>
          <Link to="/influencer-marketing-agency-nyc/" className="btn-primary btn-invert">
            Influencer Marketing ↗
          </Link>
        </div>
      </section>
    </>
  )
}
