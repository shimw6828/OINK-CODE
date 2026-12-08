<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Chart from 'chart.js/auto'
import { useLanguage } from '../composables/useLanguage.js'

const props = defineProps({ benchmark: { type: Object, required: true } })
const { t } = useLanguage()
const canvas = ref(null)
const position = ref(0)
const windowPoints = 100
const maxPosition = computed(() => Math.max(0, props.benchmark.positions.length - windowPoints))
const endIndex = computed(() => Math.min(props.benchmark.positions.length - 1, position.value + windowPoints - 1))
const rangeText = computed(() => `${props.benchmark.chrom}:${props.benchmark.positions[position.value].toLocaleString()}–${props.benchmark.positions[endIndex.value].toLocaleString()} bp`)
let chart

function visibleData() {
  const end = position.value + windowPoints
  return {
    labels: props.benchmark.positions.slice(position.value, end),
    truth: props.benchmark.truth.slice(position.value, end),
    prediction: props.benchmark.prediction.slice(position.value, end),
  }
}

function draw() {
  if (!canvas.value) return
  const data = visibleData()
  chart = new Chart(canvas.value, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        { label: t.value.groundTruth, data: data.truth, borderColor: '#2563eb', borderWidth: 1.5, pointRadius: 0, tension: 0.1 },
        { label: t.value.prediction, data: data.prediction, borderColor: '#ef4444', borderWidth: 1.5, pointRadius: 0, tension: 0.1 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false, animation: false,
      interaction: { mode: 'index', intersect: false },
      plugins: { legend: { position: 'top' } },
      scales: {
        x: { title: { display: true, text: t.value.coordinate }, ticks: { maxTicksLimit: 8 } },
        y: { beginAtZero: true, title: { display: true, text: t.value.signalIntensity } },
      },
    },
  })
}

watch(position, () => {
  if (!chart) return
  const data = visibleData()
  chart.data.labels = data.labels
  chart.data.datasets[0].data = data.truth
  chart.data.datasets[1].data = data.prediction
  chart.update('none')
})

watch(t, (text) => {
  if (!chart) return
  chart.data.datasets[0].label = text.groundTruth
  chart.data.datasets[1].label = text.prediction
  chart.options.scales.x.title.text = text.coordinate
  chart.options.scales.y.title.text = text.signalIntensity
  chart.update('none')
})

onMounted(async () => { await nextTick(); draw() })
onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div class="chart-heading"><h2>{{ t.chartTitle }}</h2><span>{{ rangeText }}</span></div>
  <div class="chart-box"><canvas ref="canvas"></canvas></div>
  <div class="slider-panel">
    <label for="genome-position">{{ t.sliderLabel(Math.min(windowPoints, benchmark.positions.length)) }}</label>
    <input id="genome-position" v-model.number="position" type="range" min="0" :max="maxPosition" :disabled="maxPosition === 0" />
    <div class="slider-ends"><span>{{ benchmark.start.toLocaleString() }} bp</span><span>{{ benchmark.end.toLocaleString() }} bp</span></div>
  </div>
</template>
