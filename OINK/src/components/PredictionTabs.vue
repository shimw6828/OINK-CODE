<script setup>
import { useLanguage } from '../composables/useLanguage.js'

const { t } = useLanguage()
</script>

<template>
  <section class="prediction-tabs">
    <nav class="prediction-tab-list" :aria-label="t.predictionPages">
      <RouterLink class="prediction-tab" to="/">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 2 5 13h6l-1 9 9-12h-6l.5-8Z" fill="currentColor" stroke="currentColor" stroke-linejoin="round" /></svg>
        <span>{{ t.quickTab }}</span>
      </RouterLink>
      <RouterLink class="prediction-tab" to="/predict/track">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3v17h18M6 15l4-4 3 2 5-6M16 7h2v2" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /></svg>
        <span>{{ t.trackTab }}</span>
      </RouterLink>
      <RouterLink class="prediction-tab" to="/predict/3d">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 2 8 4.5v9L12 20l-8-4.5v-9L12 2Zm0 0v9m8-4.5-8 4.5-8-4.5M12 11v9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" /></svg>
        <span>{{ t.threeDTab }}</span>
      </RouterLink>
    </nav>
    <div class="prediction-tab-panel"><slot /></div>
  </section>
</template>
