<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import BenchmarkChart from '../components/BenchmarkChart.vue'
import { useLanguage } from '../composables/useLanguage.js'
import { basesFromFasta, customSequenceStorageKey } from '../data/quickStart.js'

const route = useRoute()
const benchmark = ref(null)
const errorCode = ref('')
const loading = ref(true)
const customBases = ref('')
const { t } = useLanguage()
const error = computed(() => errorCode.value ? t.value[errorCode.value] : '')
const isCustom = computed(() => route.query.mode === 'custom')

async function loadBenchmark() {
  loading.value = true
  errorCode.value = ''
  try {
    const [truthResponse, predictionResponse] = await Promise.all([
      fetch('/data/test_groundtruth.json'), fetch('/data/test_predict.json'),
    ])
    if (!truthResponse.ok || !predictionResponse.ok) throw new Error('dataFetchError')
    const [truth, prediction] = await Promise.all([truthResponse.json(), predictionResponse.json()])
    if (!Array.isArray(truth.positions) || !Array.isArray(truth.values) || !Array.isArray(prediction.values)
      || !truth.positions.length || truth.positions.length !== truth.values.length
      || truth.positions.length !== prediction.values.length
      || truth.chrom !== prediction.chrom || truth.start !== prediction.start || truth.end !== prediction.end
      || truth.positions.some((pos, index) => pos !== prediction.positions?.[index])) {
      throw new Error('dataMismatchError')
    }
    benchmark.value = {
      chrom: truth.chrom, start: truth.start, end: truth.end,
      positions: truth.positions, truth: truth.values, prediction: prediction.values,
    }
  } catch (cause) {
    errorCode.value = t.value[cause.message] ? cause.message : 'loadError'
  } finally {
    loading.value = false
  }
}

watch(isCustom, (custom) => {
  benchmark.value = null
  if (custom) {
    customBases.value = basesFromFasta(sessionStorage.getItem(customSequenceStorageKey) || '')
    loading.value = false
  } else {
    customBases.value = ''
    loadBenchmark()
  }
}, { immediate: true })
</script>

<template>
  <section class="page-card result-page">
    <RouterLink class="back-link" to="/">{{ t.backHome }}</RouterLink>
    <h1>{{ isCustom ? t.customResultTitle : t.demoResultTitle }}</h1>
    <p class="muted page-intro">{{ isCustom ? t.customResultIntro : t.demoResultIntro }}</p>
    <template v-if="isCustom">
      <p v-if="customBases" class="status-message" role="status">{{ t.customPending(customBases.length) }}</p>
      <p v-else class="error-box" role="alert">{{ t.customMissing }}</p>
    </template>
    <template v-else>
      <div v-if="loading" class="loading-box" role="status"><span class="spinner"></span> {{ t.loadingData }}</div>
      <div v-else-if="error" class="error-box" role="alert">{{ error }} <button class="button button-secondary" type="button" @click="loadBenchmark">{{ t.retry }}</button></div>
      <BenchmarkChart v-else-if="benchmark" :benchmark="benchmark" />
    </template>
  </section>
</template>
