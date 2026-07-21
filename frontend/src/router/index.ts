import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import PlayerView from '../views/PlayerView.vue'
import VenueView from '../views/VenueView.vue'
import TacticalView from '../views/TacticalView.vue'
import ClaimTesterView from '../views/ClaimTesterView.vue'
import FantasyView from '../views/FantasyView.vue'
import PrmView from '../views/PrmView.vue'

const siteUrl = (import.meta.env.VITE_SITE_URL || 'https://cricverse-97b.pages.dev').replace(/\/$/, '')
const defaultDescription = 'Evidence-led cricket intelligence built from canonical delivery data.'

function setMeta(selector: string, attribute: string, content: string) {
  let element = document.head.querySelector<HTMLMetaElement>(selector)
  if (!element) {
    element = document.createElement('meta')
    element.setAttribute(attribute, selector.match(/="([^"]+)"/)?.[1] ?? '')
    document.head.append(element)
  }
  element.content = content
}

function setCanonical(path: string) {
  const canonical = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]') ?? document.head.appendChild(document.createElement('link'))
  canonical.rel = 'canonical'
  canonical.href = `${siteUrl}${path === '/' ? '/' : path}`
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: HomeView, meta: { title: 'CricVerse — Cricket Intelligence', description: defaultDescription } },
    { path: '/player/:id?', component: PlayerView, meta: { title: 'Player Insights | CricVerse', description: 'Explore delivery-derived player career, form, and pressure performance.' } },
    { path: '/prm', component: PrmView, meta: { title: 'Pressure Resistance Model | CricVerse', description: 'Compare versioned batting and bowling pressure-resistance scores.' } },
    { path: '/venue/:id?', component: VenueView, meta: { title: 'Venue & Pitch Profiler | CricVerse', description: 'Explore venue behaviour through canonical innings and match context.' } },
    { path: '/tactical', component: TacticalView, meta: { title: 'Tactical XI Lab | CricVerse', description: 'Build an evidence-led cricket XI from selected squads and venue context.' } },
    { path: '/claim', component: ClaimTesterView, meta: { title: 'Claim Tester | CricVerse', description: 'Evaluate measurable cricket claims against canonical analytics.' } },
    { path: '/fantasy', component: FantasyView, meta: { title: 'Fantasy & Strategy Assist | CricVerse', description: 'Get scenario-based fantasy and strategy recommendations from selected squads.' } },
  ],
})

router.afterEach(to => {
  const title = String(to.meta.title || 'CricVerse — Cricket Intelligence')
  const description = String(to.meta.description || defaultDescription)
  document.title = title
  setMeta('meta[name="description"]', 'name', description)
  setMeta('meta[property="og:title"]', 'property', title)
  setMeta('meta[property="og:description"]', 'property', description)
  setMeta('meta[property="og:url"]', 'property', `${siteUrl}${to.path === '/' ? '/' : to.path}`)
  setMeta('meta[name="twitter:title"]', 'name', title)
  setMeta('meta[name="twitter:description"]', 'name', description)
  setCanonical(to.path)
})

export default router
