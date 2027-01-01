import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  FormError,
  submitCreatorApplication,
  type CreatorApplicationInput,
} from '../api/client'
import { AUDIENCE_SIZES, NICHES } from '../data/creatorCollective'
import { trackCreatorApplication } from '../lib/consent'

type Field =
  | 'name'
  | 'email'
  | 'city'
  | 'instagram'
  | 'tiktok'
  | 'portfolio_url'
  | 'audience_size'
  | 'niches'
  | 'is_adult'

type Errors = Partial<Record<Field, string>>

const EMPTY: CreatorApplicationInput = {
  name: '',
  email: '',
  city: '',
  instagram: '',
  tiktok: '',
  portfolio_url: '',
  audience_size: '',
  niches: [],
  rate_note: '',
  about: '',
  is_adult: false,
  website: '',
}

/** Checked in this order, so focus lands on the first problem from the top. */
const FIELD_ORDER: Field[] = [
  'name',
  'email',
  'city',
  'audience_size',
  'instagram',
  'tiktok',
  'portfolio_url',
  'niches',
  'is_adult',
]

/** The element to focus for each field. Niches is a group, so its first box. */
const FOCUS_ID: Record<Field, string> = {
  name: 'creator-name',
  email: 'creator-email',
  city: 'creator-city',
  instagram: 'creator-instagram',
  tiktok: 'creator-tiktok',
  portfolio_url: 'creator-portfolio',
  audience_size: 'creator-audience',
  niches: `creator-niche-${NICHES[0].value}`,
  is_adult: 'creator-adult',
}

function validate(form: CreatorApplicationInput): Errors {
  const e: Errors = {}
  if (!form.name.trim()) e.name = 'Name is required.'
  if (!form.email.trim()) e.email = 'Email is required.'
  else if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) e.email = 'Enter a valid email address.'
  if (!form.city.trim()) e.city = 'Tell us where you are based.'
  if (!form.audience_size) e.audience_size = 'Choose your audience size.'
  if (!form.instagram.trim() && !form.tiktok.trim() && !form.portfolio_url.trim()) {
    e.instagram = 'Add at least one place we can see your work: Instagram, TikTok or a portfolio link.'
  }
  if (form.niches.length === 0) e.niches = 'Choose at least one category.'
  if (!form.is_adult) e.is_adult = 'You must be 18 or older to apply.'
  return e
}

/**
 * The Creator Collective application.
 *
 * Asks only for what is needed to cast a campaign: who the creator is, where
 * they are, what they make and where to see it. A media kit is taken as a link
 * rather than an upload, so nothing a visitor sends is ever stored as a file.
 */
export default function CreatorApplicationForm() {
  const [form, setForm] = useState<CreatorApplicationInput>(EMPTY)
  const [errors, setErrors] = useState<Errors>({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(false)
  const successRef = useRef<HTMLHeadingElement>(null)

  // The confirmation replaces a much taller form. Moving focus to it brings it
  // into view and announces it, rather than leaving the visitor looking at
  // whatever slid up into the space the form left behind.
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

  function toggleNiche(value: string) {
    setForm((prev) => ({
      ...prev,
      niches: prev.niches.includes(value)
        ? prev.niches.filter((n) => n !== value)
        : [...prev.niches, value],
    }))
    setErrors((prev) => ({ ...prev, niches: undefined }))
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
      await submitCreatorApplication(form)
      trackCreatorApplication()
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
          Your application is in.
        </h3>
        <p>
          Thank you. Each application is reviewed by a person at Avenue One, and we will
          be in touch when a campaign fits what you do.
        </p>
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
        <h3 className="form-title">Apply to join</h3>

        {serverError && (
          <div className="form-alert" role="alert">
            {serverError}
          </div>
        )}

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="creator-name">Your name</label>
            <input
              id="creator-name"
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
            <label htmlFor="creator-email">Email</label>
            <input
              id="creator-email"
              type="email"
              name="email"
              autoComplete="email"
              maxLength={254}
              className={errors.email ? 'error' : ''}
              aria-invalid={Boolean(errors.email)}
              aria-describedby={describe('email')}
              value={form.email}
              onChange={handleChange}
            />
            {errorMsg('email')}
          </div>
        </div>

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="creator-city">Based in</label>
            <input
              id="creator-city"
              type="text"
              name="city"
              autoComplete="address-level2"
              maxLength={80}
              placeholder="Brooklyn, NY"
              className={errors.city ? 'error' : ''}
              aria-invalid={Boolean(errors.city)}
              aria-describedby={describe('city')}
              value={form.city}
              onChange={handleChange}
            />
            {errorMsg('city')}
          </div>

          <div className="form-field">
            <label htmlFor="creator-audience">Total audience</label>
            <select
              id="creator-audience"
              name="audience_size"
              className={errors.audience_size ? 'error' : ''}
              aria-invalid={Boolean(errors.audience_size)}
              aria-describedby={describe('audience_size')}
              value={form.audience_size}
              onChange={handleChange}
            >
              <option value="">Across all platforms</option>
              {AUDIENCE_SIZES.map((size) => (
                <option key={size.value} value={size.value}>
                  {size.label}
                </option>
              ))}
            </select>
            {errorMsg('audience_size')}
          </div>
        </div>

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="creator-instagram">Instagram</label>
            <input
              id="creator-instagram"
              type="text"
              name="instagram"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              maxLength={120}
              placeholder="@yourname"
              className={errors.instagram ? 'error' : ''}
              aria-invalid={Boolean(errors.instagram)}
              aria-describedby={describe('instagram')}
              value={form.instagram}
              onChange={handleChange}
            />
          </div>

          <div className="form-field">
            <label htmlFor="creator-tiktok">TikTok</label>
            <input
              id="creator-tiktok"
              type="text"
              name="tiktok"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              maxLength={120}
              placeholder="@yourname"
              className={errors.tiktok ? 'error' : ''}
              aria-invalid={Boolean(errors.tiktok)}
              aria-describedby={describe('tiktok')}
              value={form.tiktok}
              onChange={handleChange}
            />
            {errorMsg('tiktok')}
          </div>
        </div>
        {/* Below the pair rather than inside one column: the "at least one"
            message is about both handles and the link that follows. */}
        {errors.instagram && (
          <p className="error-msg form-row-error" id="creator-instagram-error">
            {errors.instagram}
          </p>
        )}

        <div className="form-field">
          <label htmlFor="creator-portfolio">
            Media kit or portfolio link <span className="form-optional">(optional)</span>
          </label>
          <input
            id="creator-portfolio"
            type="url"
            name="portfolio_url"
            autoComplete="url"
            autoCapitalize="none"
            spellCheck={false}
            maxLength={300}
            placeholder="https://"
            className={errors.portfolio_url ? 'error' : ''}
            aria-invalid={Boolean(errors.portfolio_url)}
            aria-describedby={describe('portfolio_url')}
            value={form.portfolio_url}
            onChange={handleChange}
          />
          {errorMsg('portfolio_url')}
        </div>

        <fieldset
          className="form-field choice-field"
          aria-describedby={errors.niches ? `${FOCUS_ID.niches}-error` : undefined}
        >
          <legend>What you create</legend>
          <div className="choice-grid">
            {NICHES.map((niche) => (
              <label className="choice" key={niche.value}>
                <input
                  id={`creator-niche-${niche.value}`}
                  type="checkbox"
                  checked={form.niches.includes(niche.value)}
                  onChange={() => toggleNiche(niche.value)}
                />
                <span>{niche.label}</span>
              </label>
            ))}
          </div>
          {errorMsg('niches')}
        </fieldset>

        <div className="form-field">
          <label htmlFor="creator-rate">
            Typical rate for one Reel or TikTok <span className="form-optional">(optional)</span>
          </label>
          <input
            id="creator-rate"
            type="text"
            name="rate_note"
            autoComplete="off"
            maxLength={160}
            placeholder="A rough figure is fine"
            value={form.rate_note}
            onChange={handleChange}
          />
        </div>

        <div className="hp-field" aria-hidden="true">
          <label htmlFor="creator-website">Leave this field empty</label>
          <input
            id="creator-website"
            type="text"
            name="website"
            tabIndex={-1}
            autoComplete="off"
            value={form.website}
            onChange={handleChange}
          />
        </div>

        <div className="form-field">
          <label htmlFor="creator-about">
            Anything else we should know <span className="form-optional">(optional)</span>
          </label>
          <textarea
            id="creator-about"
            name="about"
            rows={4}
            maxLength={5000}
            placeholder="Brands you have worked with, formats you enjoy, languages you create in"
            value={form.about}
            onChange={handleChange}
          />
        </div>

        <div className="form-field check-field">
          <label className="check">
            <input
              id="creator-adult"
              type="checkbox"
              checked={form.is_adult}
              aria-invalid={Boolean(errors.is_adult)}
              aria-describedby={describe('is_adult')}
              onChange={(e) => {
                setForm((prev) => ({ ...prev, is_adult: e.target.checked }))
                setErrors((prev) => ({ ...prev, is_adult: undefined }))
              }}
            />
            <span>I am 18 or older.</span>
          </label>
          {errorMsg('is_adult')}
        </div>

        <button type="submit" className="btn-primary form-submit" disabled={submitting}>
          {submitting ? 'Sending…' : 'Send Application ↗'}
        </button>

        <p className="form-note">
          Joining is free. We use what you send to consider you for campaigns, as set out
          in our <Link to="/privacy/" className="text-link">Privacy Policy</Link>.
        </p>
      </form>
    </div>
  )
}
