import data from './creatorCollective.json'

export interface CollectiveSection {
  title: string
  body: string
}

export interface CollectiveOption {
  value: string
  label: string
}

export interface CollectivePage {
  slug: string
  name: string
  eyebrow: string
  h1Lead: string
  h1Accent: string
  intro: string
  metaTitle: string
  metaDescription: string
  principlesLabel: string
  principlesTitle: string
  principles: CollectiveSection[]
  stepsLabel: string
  stepsTitle: string
  steps: CollectiveSection[]
  fitsTitle: string
  fits: CollectiveSection[]
  faqs: [string, string][]
}

export const COLLECTIVE_PAGE = data.page as CollectivePage
export const COLLECTIVE_PATH = `/${COLLECTIVE_PAGE.slug}/`

/** Content categories a creator can tick on the application. */
export const NICHES = data.niches as CollectiveOption[]

/** Combined audience across platforms, as ranges rather than exact counts. */
export const AUDIENCE_SIZES = data.audienceSizes as CollectiveOption[]

/** When a brand wants its campaign to run. */
export const BRIEF_TIMELINES = data.briefTimelines as CollectiveOption[]
