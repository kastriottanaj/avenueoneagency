import type { BlogPost, Category, PaginatedResponse } from '../types'

const API_BASE = '/api'

export async function getBlogPosts(params?: {
  page?: number
  category?: string
  tag?: string
  q?: string
}): Promise<PaginatedResponse<BlogPost>> {
  const qs = new URLSearchParams()
  if (params?.page) qs.set('page', String(params.page))
  if (params?.category) qs.set('category', params.category)
  if (params?.tag) qs.set('tag', params.tag)
  if (params?.q) qs.set('q', params.q)
  const res = await fetch(`${API_BASE}/blog/?${qs}`)
  if (!res.ok) throw new Error('Failed to fetch posts')
  return res.json()
}

export async function getBlogPost(slug: string): Promise<BlogPost> {
  const res = await fetch(`${API_BASE}/blog/${slug}/`)
  if (!res.ok) throw new Error('Failed to fetch post')
  return res.json()
}

export async function getCategories(): Promise<Category[]> {
  const res = await fetch(`${API_BASE}/blog/categories/`)
  if (!res.ok) throw new Error('Failed to fetch categories')
  return res.json()
}

export async function submitContact(data: {
  name: string
  email: string
  phone?: string
  message: string
  /** Honeypot — sent through so the server can score it. Always empty. */
  website?: string
}): Promise<{ success: boolean }> {
  const res = await fetch(`${API_BASE}/contact/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error((err as { error?: string }).error || 'Failed to send message')
  }
  return res.json()
}

export async function subscribeNewsletter(data: {
  email: string
}): Promise<{ success: boolean }> {
  const res = await fetch(`${API_BASE}/newsletter/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error((err as { error?: string }).error || 'Failed to subscribe')
  }
  return res.json()
}

/** A rejected form submission, with the field the server blamed when it named one. */
export class FormError extends Error {
  field?: string

  constructor(message: string, field?: string) {
    super(message)
    this.name = 'FormError'
    this.field = field
  }
}

async function postForm(path: string, data: unknown): Promise<{ success: boolean }> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (res.status === 429) {
    // The rate limiter answers in its own words, which name a wait in seconds.
    throw new FormError(
      'Too many submissions from this connection. Please try again in an hour, or email us instead.',
    )
  }
  if (!res.ok) {
    const err = (await res.json().catch(() => ({}))) as { error?: string; field?: string }
    throw new FormError(err.error || 'Something went wrong. Please try again.', err.field)
  }
  return res.json()
}

export interface CreatorApplicationInput {
  name: string
  email: string
  city: string
  instagram: string
  tiktok: string
  portfolio_url: string
  audience_size: string
  niches: string[]
  rate_note: string
  about: string
  is_adult: boolean
  /** Honeypot. Always empty for a real visitor. */
  website: string
}

export function submitCreatorApplication(data: CreatorApplicationInput) {
  return postForm('/creators/apply/', data)
}

export interface CampaignBriefInput {
  name: string
  company: string
  email: string
  plan: string
  timeline: string
  budget: string
  /** Honeypot. Always empty for a real visitor. */
  website: string
}

export function submitCampaignBrief(data: CampaignBriefInput) {
  return postForm('/campaign-brief/', data)
}
