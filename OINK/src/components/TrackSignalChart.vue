<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import Chart from 'chart.js/auto'
import zoomPlugin from 'chartjs-plugin-zoom'
import { useLanguage } from '../composables/useLanguage.js'

const props = defineProps({ track: { type: Object, required: true }, numBins: { type: Number, required: true }, color: { type: String, required: true } })
const { t } = useLanguage()
const canvas = ref(null)
let chart
Chart.register(zoomPlugin)

const plotBorderPlugin = {
  id: 'plotBorder',
  afterDraw(currentChart) {
    const { ctx, chartArea } = currentChart
    ctx.save()
    ctx.strokeStyle = '#475569'
    ctx.lineWidth = 1.5
    ctx.strokeRect(chartArea.left, chartArea.top, chartArea.right - chartArea.left, chartArea.bottom - chartArea.top)
    ctx.restore()
  },
}

function trackName() { return props.track.name?.trim() || t.value.trackNumber(props.track.index + 1) }
function changeZoom(factor) {
  if (!chart) return
  const maxBin = props.numBins - 1
  const { min, max } = chart.scales.x
  const width = Math.min(maxBin, Math.max(10, (max - min) * factor))
  const center = (min + max) / 2
  const nextMin = Math.max(0, Math.min(maxBin - width, center - width / 2))
  chart.zoomScale('x', { min: nextMin, max: nextMin + width }, 'none')
}
function move(direction) {
  if (!chart) return
  const maxBin = props.numBins - 1
  const { min, max } = chart.scales.x
  const width = max - min
  const nextMin = Math.max(0, Math.min(maxBin - width, min + direction * width * .4))
  chart.zoomScale('x', { min: nextMin, max: nextMin + width }, 'none')
}
function resetView() {
  chart?.resetZoom('none')
}

onMounted(() => {
  const maxBin = props.numBins - 1
  chart = new Chart(canvas.value, {
    type: 'line',
    data: { datasets: [{ label: trackName(), data: props.track.values.map((y, x) => ({ x, y })), borderColor: props.color, borderWidth: 1.5, pointRadius: 0 }] },
    options: { responsive: true, maintainAspectRatio: false, animation: false, parsing: false, normalized: true,
      scales: {
        x: { type: 'linear', min: 0, max: maxBin, title: { display: true, text: t.value.binIndex }, ticks: { maxTicksLimit: 10 }, grid: { color: '#d1d5db', drawTicks: false }, border: { color: '#475569', width: 1.5, dash: [5, 4] } },
        y: { title: { display: true, text: t.value.signalIntensity }, grid: { color: '#d1d5db', drawTicks: false }, border: { color: '#475569', width: 1.5, dash: [5, 4] } },
      },
      plugins: { legend: { position: 'top', align: 'end', labels: { color: '#334155', boxWidth: 34 } }, zoom: {
        limits: { x: { min: 0, max: maxBin, minRange: 10 } },
        pan: { enabled: true, mode: 'x' },
        zoom: { wheel: { enabled: true }, pinch: { enabled: true }, mode: 'x' },
      } },
    },
    plugins: [plotBorderPlugin],
  })
})
watch(t, () => {
  if (!chart) return
  chart.data.datasets[0].label = trackName()
  chart.options.scales.x.title.text = t.value.binIndex
  chart.options.scales.y.title.text = t.value.signalIntensity
  chart.update('none')
})
onUnmounted(() => chart?.destroy())
</script>

<template>
  <section class="individual-track">
    <div class="track-toolbar">
      <h2>{{ trackName() }}</h2>
      <div class="track-controls">
        <button class="button button-secondary" type="button" @click="move(-1)">←</button>
        <button class="button button-secondary" type="button" @click="changeZoom(.5)">{{ t.zoomIn }}</button>
        <button class="button button-secondary" type="button" @click="changeZoom(2)">{{ t.zoomOut }}</button>
        <button class="button button-secondary" type="button" @click="move(1)">→</button>
        <button class="button button-secondary" type="button" @click="resetView">{{ t.resetView }}</button>
      </div>
    </div>
    <div class="chart-box track-chart"><canvas ref="canvas"></canvas></div>
  </section>
</template>
