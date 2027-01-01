import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { FormError, submitCampaignBrief, type CampaignBriefInput } from '../api/client'
import { BRIEF_TIMELINES } from '../data/creatorCollective'
import { trackCampaignBrief } from '../lib/consent'

type Field = 'name' | 'company' | 'email' | 'plan' | 'timeline'
type Errors = Partial<Record<Field, string>>

const EMPTY: CampaignBriefInput = {
  name: '',
  company: '',
  email: '',
  plan: '',
  timeline: '',
  budget: '',
  website: '',
}

const FIELD_ORDER: Field[] = ['name', 'company', 'email', 'plan', 'timeline']

const FOCUS_ID: Record<Field, string> = {
  name: 'brief-name',
  company: 'brief-company',
  email: 'brief-email',
  plan: 'brief-plan',
  timeline: 'brief-timeline',
}

function validate(form: CampaignBriefInput): Errors {
  const e: Errors = {}
  if (!form.name.trim()) e.name = 'Name is required.'
  if (!form.company.trim()) e.company = 'Tell us the brand or venue.'
  if (!form.email.trim()) e.email = 'Email is required.'
  else if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) e.email = 'Enter a valid email address.'
  if (!form.plan.trim()) e.plan = 'Tell us what you are planning.'
  return e
}

/**
 * A brand's brief for a creator campaign.
 *
 * The general contact form takes a name and a message, which is not enough to
 * start casting. This asks for the three things a first reply depends on: what
 * the campaign is for, when it runs and roughly what it can spend.
 */
export default function CampaignBriefForm() {
  const [form, setForm] = useState<CampaignBriefInput>(EMPTY)
  const [errors, setErrors] = useState<Errors>({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)
  const successRef = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    if (success) successRef.current?.focus()
  }, [success])

  function focusFirst(found: Errors) {
    const first = FIELD_ORDER.find((field) => found[field])
    if (first) document.getElementById(FOCUS_ID[first])?.focus()
  }

  function handleChange(
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>,
  ) {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
    setErrors((prev) => ({ ...prev, [name]: undefined }))
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const found = validate(form)
    setErrors(found)
    if (Object.keys(found).length > 0) {
      focusFirst(found)
      return
    }

    setSubmitting(true)
    setServerError('')
    try {
      await submitCampaignBrief(form)
      trackCampaignBrief()
      setSuccess(true)
      setForm(EMPTY)
    } catch (err) {
      const field = err instanceof FormError ? (err.field as Field | undefined) : undefined
      const message = err instanceof Error ? err.message : 'Something went wrong. Please try again.'
      if (field && field in FOCUS_ID) {
        const fieldError = { [field]: message } as Errors
        setErrors(fieldError)
        focusFirst(fieldError)
      } else {
        setServerError(message)
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (success) {
    return (
      <div className="contact-form card-dark form-success" role="status">
        <span className="section-label">Received</span>
        <h3 ref={successRef} tabIndex={-1}>
          Your brief is with us.
        </h3>
        <p>Thank you. We will reply within 24 hours with how we would approach it.</p>
      </div>
    )
  }

  const describe = (field: Field) => (errors[field] ? `${FOCUS_ID[field]}-error` : undefined)
  const errorMsg = (field: Field) =>
    errors[field] && (
      <p className="error-msg" id={`${FOCUS_ID[field]}-error`}>
        {errors[field]}
      </p>
    )

  return (
    <div className="contact-form card-dark">
      <form onSubmit={handleSubmit} noValidate>
        <h3 className="form-title">Send a campaign brief</h3>

        {serverError && (
          <div className="form-alert" role="alert">
            {serverError}
          </div>
        )}

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="brief-name">Your name</label>
            <input
              id="brief-name"
              type="text"
              name="name"
              autoComplete="name"
              maxLength={100}
              className={errors.name ? 'error' : ''}
              aria-invalid={Boolean(errors.name)}
              aria-describedby={describe('name')}
              value={form.name}
              onChange={handleChange}
            />
            {errorMsg('name')}
          </div>

          <div className="form-field">
            <label htmlFor="brief-company">Brand or venue</label>
            <input
              id="brief-company"
              type="text"
              name="company"
              autoComplete="organization"
              maxLength={120}
              className={errors.company ? 'error' : ''}
              aria-invalid={Boolean(errors.company)}
              aria-describedby={describe('company')}
              value={form.company}
              onChange={handleChange}
            />
            {errorMsg('company')}
          </div>
        </div>

        <div className="form-field">
          <label htmlFor="brief-email">Email</label>
          <input
            id="brief-email"
            type="email"
            name="email"
            autoComplete="email"
            maxLength={254}
            placeholder="you@brand.com"
            className={errors.email ? 'error' : ''}
            aria-invalid={Boolean(errors.email)}
            aria-describedby={describe('email')}
            value={form.email}
            onChange={handleChange}
          />
          {errorMsg('email')}
        </div>

        <div className="form-field">
          <label htmlFor="brief-plan">What you are planning</label>
          <textarea
            id="brief-plan"
            name="plan"
            rows={5}
            maxLength={5000}
            placeholder="An opening, a launch, a season to fill, and who you want to reach"
            className={errors.plan ? 'error' : ''}
            aria-invalid={Boolean(errors.plan)}
            aria-describedby={describe('plan')}
            value={form.plan}
            onChange={handleChange}
          />
          {errorMsg('plan')}
        </div>

        <div className="hp-field" aria-hidden="true">
          <label htmlFor="brief-website">Leave this field empty</label>
          <input
            id="brief-website"
            type="text"
            name="website"
            tabIndex={-1}
            autoComplete="off"
            value={form.website}
            onChange={handleChange}
          />
        </div>

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="brief-timeline">
              Timeline <span className="form-optional">(optional)</span>
            </label>
            <select
              id="brief-timeline"
              name="timeline"
              className={errors.timeline ? 'error' : ''}
              aria-invalid={Boolean(errors.timeline)}
              aria-describedby={describe('timeline')}
              value={form.timeline}
              onChange={handleChange}
            >
              <option value="">Choose one</option>
              {BRIEF_TIMELINES.map((timeline) => (
                <option key={timeline.value} value={timeline.value}>
                  {timeline.label}
                </option>
              ))}
            </select>
            {errorMsg('timeline')}
          </div>

          <div className="form-field">
            <label htmlFor="brief-budget">
              Budget <span className="form-optional">(optional)</span>
            </label>
            <input
              id="brief-budget"
              type="text"
              name="budget"
              autoComplete="off"
              maxLength={80}
              placeholder="A range is fine"
              value={form.budget}
              onChange={handleChange}
            />
          </div>
        </div>

        <button type="submit" className="btn-primary form-submit" disabled={submitting}>
          {submitting ? 'Sending…' : 'Send Brief ↗'}
        </button>

        <p className="form-note">
          We use what you send to reply to your enquiry, as set out in
          our <Link to="/privacy/" className="text-link">Privacy Policy</Link>.
        </p>
      </form>
    </div>
  )
}
