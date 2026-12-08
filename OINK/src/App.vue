<script setup>
import { useLanguage } from './composables/useLanguage.js'
import { useRoute } from 'vue-router'
import { watchEffect } from 'vue'

const { language, t, toggleLanguage } = useLanguage()
const route = useRoute()

watchEffect(() => {
  document.title = `${t.value.pageTitles[route.name] || 'OINK-CODE'} | OINK-CODE`
})
</script>

<template>
  <header class="site-header">
    <div class="header-inner">
      <RouterLink class="brand" to="/" :aria-label="`OINK-CODE ${t.home}`"><img class="brand-logo" src="/images/gene-logo.png" alt="" width="108" height="84" /><span>{{ t.platformName }}</span></RouterLink>
      <button class="language-button" type="button" @click="toggleLanguage">🌐 {{ language === 'zh' ? 'English' : '中文' }}</button>
    </div>
  </header>
  <main class="site-main"><RouterView /></main>
</template>
