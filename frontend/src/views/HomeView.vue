<template>
  <section class="landing">
    <section class="landing-hero" aria-labelledby="hero-title">
      <div class="landing-copy reveal">
        <h1 id="hero-title">CricVerse: <span>Beyond the Scorecard</span></h1>
        <p>Transforming raw match events into actionable, strategic cricket intelligence for fans, fantasy players, and analysts.</p>
        <a class="primary-link" href="#features">Explore the Analytics</a>
      </div>
    </section>

    <section class="landing-section intro" id="how-it-works">
      <h2>From Raw Data to Tactical Genius</h2>
      <p>The game is a goldmine of data. CricVerse turns delivery-by-delivery records into a transparent analytics platform built for better cricket conversations and decisions.</p>
    </section>

    <section class="landing-section feature-section" id="features">
      <h2>The Ultimate Cricketing Edge</h2>
      <p class="section-lede">Evidence-led tools for a deeper understanding of the game.</p>
      <div class="feature-grid">
        <RouterLink v-for="feature in features" :key="feature.title" :to="feature.to" class="feature-card">
          <span class="feature-icon" aria-hidden="true">{{ feature.code }}</span>
          <h3>{{ feature.title }}</h3><p>{{ feature.detail }}</p>
        </RouterLink>
      </div>
    </section>

    <section class="landing-section roadmap" id="roadmap">
      <h2>The Future of Cricket Analytics</h2>
      <p class="section-lede">CricVerse is designed to evolve without compromising provenance.</p>
      <ol>
        <li v-for="item in roadmap" :key="item.title"><h3>{{ item.title }}</h3><p>{{ item.detail }}</p></li>
      </ol>
    </section>
  </section>
</template>

<script setup lang="ts">
const features = [
  { code: '01', title: 'Pressure Resistance Model', detail: 'Identify players who thrive under pressure through reproducible match context.', to: '/prm' },
  { code: '02', title: 'Match Fixture Intelligence', detail: 'Build evidence-backed tactical squads for a selected fixture.', to: '/tactical' },
  { code: '03', title: 'Venue & Pitch Analysis', detail: 'Decode venue behaviour from real innings and outcomes.', to: '/venue' },
  { code: '04', title: 'Player Insight Hub', detail: 'Explore form, pressure performance, and career context.', to: '/player' },
  { code: '05', title: 'Claim Testing Engine', detail: 'Test measurable cricket assertions and preserve uncertainty.', to: '/claim' },
  { code: '06', title: 'Fantasy & Strategy Assist', detail: 'Rank an explicitly selected squad using transparent inputs.', to: '/fantasy' },
]
const roadmap = [
  { title: 'Advanced Data Visualizations', detail: 'Interactive views for pressure, form, and venue context.' },
  { title: 'Live Match Integration', detail: 'Future live feeds will remain separate from canonical historical facts.' },
  { title: 'AI-Powered Projections', detail: 'Model outputs will always be versioned and backtested before publication.' },
  { title: 'Interactive Filters & Reports', detail: 'More ways to construct, inspect, and share analytical questions.' },
]
</script>
