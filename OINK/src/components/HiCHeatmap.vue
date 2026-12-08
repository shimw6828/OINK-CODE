<script setup>
import { onMounted, ref } from 'vue'
import { getHiCMatrix } from '../data/jobs.js'
import { useLanguage } from '../composables/useLanguage.js'

const props = defineProps({ heatmap: { type: Object, required: true } })
const { t } = useLanguage()
const canvas = ref(null)
const loading = ref(true)
const error = ref(false)
const hover = ref(null)
const zoomLevel = ref(1)
const viewRange = ref({ x0: 0, x1: props.heatmap.size - 1, y0: 0, y1: props.heatmap.size - 1 })
let values
let sourceCanvas
let viewport = { x: 0, y: 0, scale: 1 }
let drag = null

function color(value) {
  const amount = Math.min(1, Math.max(0, value < 0 ? (value + 1) : value / 6))
  if (value < 0) return [Math.round(235 * amount + 43 * (1 - amount)), Math.round(242 * amount + 108 * (1 - amount)), Math.round(251 * amount + 176 * (1 - amount))]
  return [Math.round(246 * amount + 235 * (1 - amount)), Math.round(70 * amount + 242 * (1 - amount)), Math.round(45 * amount + 251 * (1 - amount))]
}

async function render() {
  loading.value = true
  error.value = false
  try {
    const buffer = await getHiCMatrix(props.heatmap.data_url)
    const size = props.heatmap.size
    if (buffer.byteLength !== size * size * 4) throw new Error('Unexpected matrix size')
    values = new Float32Array(buffer)
    sourceCanvas = document.createElement('canvas')
    sourceCanvas.width = size
    sourceCanvas.height = size
    const context = sourceCanvas.getContext('2d', { alpha: false })
    const image = context.createImageData(size, size)
    for (let index = 0; index < values.length; index += 1) {
      const [red, green, blue] = color(values[index])
      const offset = index * 4
      image.data[offset] = red
      image.data[offset + 1] = green
      image.data[offset + 2] = blue
      image.data[offset + 3] = 255
    }
    context.putImageData(image, 0, 0)
    drawViewport()
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
}

function drawViewport() {
  if (!sourceCanvas || !canvas.value) return
  const size = props.heatmap.size
  const visible = size / viewport.scale
  viewport.x = Math.max(0, Math.min(size - visible, viewport.x))
  viewport.y = Math.max(0, Math.min(size - visible, viewport.y))
  const context = canvas.value.getContext('2d', { alpha: false })
  context.imageSmoothingEnabled = false
  context.clearRect(0, 0, size, size)
  context.drawImage(sourceCanvas, viewport.x, viewport.y, visible, visible, 0, 0, size, size)
  zoomLevel.value = viewport.scale
  viewRange.value = {
    x0: Math.floor(viewport.x), x1: Math.min(size - 1, Math.ceil(viewport.x + visible) - 1),
    y0: Math.floor(viewport.y), y1: Math.min(size - 1, Math.ceil(viewport.y + visible) - 1),
  }
}

function changeZoom(factor, anchorX = .5, anchorY = .5) {
  if (!sourceCanvas) return
  const size = props.heatmap.size
  const nextScale = Math.max(1, Math.min(16, viewport.scale * factor))
  if (nextScale === viewport.scale) return
  const oldVisible = size / viewport.scale
  const nextVisible = size / nextScale
  viewport.x += anchorX * (oldVisible - nextVisible)
  viewport.y += anchorY * (oldVisible - nextVisible)
  viewport.scale = nextScale
  drawViewport()
}

function resetView() {
  viewport = { x: 0, y: 0, scale: 1 }
  drawViewport()
}

function onWheel(event) {
  const box = canvas.value.getBoundingClientRect()
  changeZoom(event.deltaY < 0 ? 1.25 : .8,
    (event.clientX - box.left) / box.width, (event.clientY - box.top) / box.height)
  showCell(event)
}

function onPointerDown(event) {
  if (!values || viewport.scale === 1) return
  drag = { x: event.clientX, y: event.clientY }
  canvas.value.setPointerCapture(event.pointerId)
  event.preventDefault()
}

function onPointerMove(event) {
  if (drag) {
    const box = canvas.value.getBoundingClientRect()
    const visible = props.heatmap.size / viewport.scale
    viewport.x -= (event.clientX - drag.x) * visible / box.width
    viewport.y -= (event.clientY - drag.y) * visible / box.height
    drag = { x: event.clientX, y: event.clientY }
    drawViewport()
  }
  showCell(event)
}

function onPointerUp(event) {
  drag = null
  if (canvas.value?.hasPointerCapture(event.pointerId)) canvas.value.releasePointerCapture(event.pointerId)
}

function showCell(event) {
  if (!values) return
  const box = canvas.value.getBoundingClientRect()
  const size = props.heatmap.size
  const visible = size / viewport.scale
  const x = Math.min(size - 1, Math.max(0, Math.floor(viewport.x + (event.clientX - box.left) * visible / box.width)))
  const y = Math.min(size - 1, Math.max(0, Math.floor(viewport.y + (event.clientY - box.top) * visible / box.height)))
  hover.value = { x, y, value: values[y * size + x].toFixed(3) }
}

onMounted(render)
</script>

<template>
  <article class="hic-card">
    <div class="hic-card-heading">
      <h2>{{ heatmap.tissue }}</h2>
      <span class="muted">{{ zoomLevel.toFixed(1) }}×</span>
    </div>
    <div class="hic-controls">
      <button class="button button-secondary" type="button" :disabled="loading || zoomLevel >= 16" @click="changeZoom(2)">{{ t.zoomIn }}</button>
      <button class="button button-secondary" type="button" :disabled="loading || zoomLevel <= 1" @click="changeZoom(.5)">{{ t.zoomOut }}</button>
      <button class="button button-secondary" type="button" :disabled="loading || zoomLevel <= 1" @click="resetView">{{ t.resetView }}</button>
    </div>
    <p v-if="error" class="error-box" role="alert">{{ t.hicLoadError }} <button type="button" class="button button-secondary" @click="render">{{ t.retry }}</button></p>
    <div class="hic-plot">
      <span v-if="loading" class="loading-box" role="status"><span class="spinner"></span>{{ t.loadingResult }}</span>
      <canvas ref="canvas" :width="heatmap.size" :height="heatmap.size" :aria-label="t.hicCanvasLabel(heatmap.tissue)" @wheel.prevent="onWheel" @pointerdown="onPointerDown" @pointermove="onPointerMove" @pointerup="onPointerUp" @pointercancel="onPointerUp" @pointerleave="hover = null"></canvas>
    </div>
    <div class="hic-axis"><span>{{ viewRange.x0 }}</span><span>{{ t.hicBinAxis }}</span><span>{{ viewRange.x1 }}</span></div>
    <p class="muted hic-view-range">{{ t.hicViewRange(viewRange.x0, viewRange.x1, viewRange.y0, viewRange.y1) }}</p>
    <div class="hic-scale"><span>−1</span><span class="hic-scale-bar" aria-hidden="true"></span><span>0</span><span class="hic-scale-bar hic-scale-positive" aria-hidden="true"></span><span>6</span></div>
    <p class="muted hic-cell-readout">{{ hover ? t.hicCell(hover.x, hover.y, hover.value) : t.hicHoverHint }}</p>
  </article>
</template>
