<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getJob } from '../data/jobs.js'
import { useLanguage } from '../composables/useLanguage.js'

const route = useRoute()
const router = useRouter()
const { t } = useLanguage()
const elapsed = ref(0)
const error = ref(false)
const failed = ref(false)
let pollingTimer
let clockTimer
let active = true

async function poll() {
  if (!active) return
  try {
    const job = await getJob(route.params.jobId)
    if (!active) return
    error.value = false
    elapsed.value = Math.max(elapsed.value, job.elapsed_seconds)
    if (job.status === 'failed') {
      failed.value = true
      clearTimeout(pollingTimer)
      clearInterval(clockTimer)
      return
    }
    if (job.status === 'completed') {
      await router.replace({ name: 'job-result', params: { jobId: job.job_id } })
      return
    }
    pollingTimer = setTimeout(poll, 1000)
  } catch {
    if (active) error.value = true
  }
}

onMounted(() => {
  clockTimer = setInterval(() => {
    if (!error.value) elapsed.value += 0.1
  }, 100)
  void poll()
})
onUnmounted(() => {
  active = false
  clearTimeout(pollingTimer)
  clearInterval(clockTimer)
})
</script>

<template>
  <section class="page-card job-page">
    <RouterLink class="back-link" to="/">{{ t.backHome }}</RouterLink>
    <div v-if="!failed" class="job-wait-icon"><span class="spinner"></span></div>
    <h1>{{ failed ? t.jobFailedTitle : t.waitTitle }}</h1>
    <p v-if="!failed" class="muted">{{ t.waitIntro }}</p>
    <div class="job-time"><strong>{{ Math.floor(elapsed) }}</strong><span>{{ t.secondsElapsed }}</span></div>
    <p class="job-id">{{ t.jobId }}: {{ route.params.jobId }}</p>
    <p v-if="failed" class="error-box" role="alert">{{ t.jobFailedMessage }}</p>
    <p v-if="error" class="error-box" role="alert">{{ t.jobStatusError }} <button class="button button-secondary" type="button" @click="poll">{{ t.retry }}</button></p>
  </section>
</template>
