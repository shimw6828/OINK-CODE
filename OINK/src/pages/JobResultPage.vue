<script setup>
import { computed, onMounted, ref, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import { getJobResult, jobDownloadUrl } from '../data/jobs.js'
import { useLanguage } from '../composables/useLanguage.js'
import TrackSignalChart from '../components/TrackSignalChart.vue'
import HiCHeatmap from '../components/HiCHeatmap.vue'

const route = useRoute()
const { t } = useLanguage()
const result = ref(null)
const loading = ref(true)
const error = ref(false)
const selectedTrackIndices = ref([])
const selectedTissues = ref([])
const selectAllCheckbox = ref(null)
const selectAllTissuesCheckbox = ref(null)
const trackColors = ['#2563eb', '#e11d48', '#059669', '#d97706', '#7c3aed', '#0891b2', '#be185d', '#ea580c', '#475569']
const selectedTracks = computed(() => result.value?.prediction.tracks.filter((track) => selectedTrackIndices.value.includes(track.index)) || [])
const totalTracks = computed(() => result.value?.prediction.tracks.length || 0)
const allTracksSelected = computed(() => totalTracks.value > 0 && selectedTrackIndices.value.length === totalTracks.value)
const selectedHeatmaps = computed(() => result.value?.heatmaps?.filter((heatmap) => selectedTissues.value.includes(heatmap.tissue)) || [])
const allTissuesSelected = computed(() => !!result.value?.heatmaps?.length && selectedTissues.value.length === result.value.heatmaps.length)

watchEffect(() => {
  if (selectAllCheckbox.value) {
    selectAllCheckbox.value.indeterminate = selectedTrackIndices.value.length > 0 && !allTracksSelected.value
  }
  if (selectAllTissuesCheckbox.value) {
    selectAllTissuesCheckbox.value.indeterminate = selectedTissues.value.length > 0 && !allTissuesSelected.value
  }
})

function trackColor(index) { return trackColors[index] || 'hsl(' + ((index * 137.5) % 360) + ' 68% 42%)' }
function trackName(track) { return track.name?.trim() || t.value.trackNumber(track.index + 1) }
function removeTrack(index) {
  selectedTrackIndices.value = selectedTrackIndices.value.filter((item) => item !== index)
}
function toggleAllTracks() {
  selectedTrackIndices.value = allTracksSelected.value
    ? []
    : result.value?.prediction.tracks.map((track) => track.index) || []
}
function toggleAllTissues() {
  selectedTissues.value = allTissuesSelected.value ? [] : result.value?.heatmaps?.map((heatmap) => heatmap.tissue) || []
}
async function loadResult() {
  loading.value = true
  error.value = false
  try {
    result.value = await getJobResult(route.params.jobId)
    if (result.value.result_kind === 'selected_hic') {
      selectedTissues.value = result.value.heatmaps.map((heatmap) => heatmap.tissue)
    } else {
      const tracks = result.value.prediction.tracks
      selectedTrackIndices.value = (result.value.result_kind === 'selected_tracks' ? tracks : tracks.slice(0, 5))
        .map((track) => track.index)
    }
  } catch {
    error.value = true
  } finally {
    loading.value = false
  }
}
onMounted(loadResult)
</script>

<template>
  <section class="page-card result-page">
    <RouterLink class="back-link" to="/">{{ t.backHome }}</RouterLink>
    <div class="result-heading">
      <h1>{{ t.jobResultTitle }}</h1>
      <a v-if="result" class="button button-secondary result-download" :href="jobDownloadUrl(result.job_id)">{{ result.result_kind === 'selected_hic' ? t.downloadHiCData : t.downloadAllData }}</a>
    </div>
    <div v-if="loading" class="loading-box" role="status"><span class="spinner"></span>{{ t.loadingResult }}</div>
    <div v-else-if="error" class="error-box" role="alert">{{ t.jobResultError }} <button class="button button-secondary" type="button" @click="loadResult">{{ t.retry }}</button></div>
    <template v-else-if="result?.result_kind === 'selected_hic'">
      <p class="muted result-intro">{{ t.hicResultIntro }}</p>
      <div class="job-track-label">{{ t.hicSelectTissues }}</div>
      <details class="job-track-picker">
        <summary>{{ t.selectedTissueCount(selectedTissues.length) }}</summary>
        <div class="job-track-options">
          <label class="job-track-option job-track-all">
            <input ref="selectAllTissuesCheckbox" type="checkbox" :checked="allTissuesSelected" @change="toggleAllTissues" />
            <span>{{ t.selectAllTracks }}</span>
          </label>
          <label v-for="heatmap in result.heatmaps" :key="heatmap.tissue" class="job-track-option">
            <input v-model="selectedTissues" type="checkbox" :value="heatmap.tissue" />
            <span>{{ heatmap.tissue }}</span>
          </label>
        </div>
      </details>
      <div v-if="selectedHeatmaps.length" class="selected-track-list" :aria-label="t.hicSelectTissues">
        <span v-for="heatmap in selectedHeatmaps" :key="heatmap.tissue" class="selected-track-chip">
          {{ heatmap.tissue }}
          <button type="button" :aria-label="t.removeSample(heatmap.tissue)" @click="selectedTissues = selectedTissues.filter((name) => name !== heatmap.tissue)">×</button>
        </span>
      </div>
      <div class="hic-grid">
        <HiCHeatmap v-for="heatmap in selectedHeatmaps" :key="heatmap.tissue" :heatmap="heatmap" />
      </div>
    </template>
    <template v-else-if="result">
      <p class="muted result-intro">{{ t.jobResultIntro }}</p>
      <div class="job-track-label">{{ t.selectTrack }}</div>
      <details class="job-track-picker">
        <summary>{{ t.selectedTrackCount(selectedTrackIndices.length) }}</summary>
        <div class="job-track-options">
          <label class="job-track-option job-track-all">
            <input ref="selectAllCheckbox" type="checkbox" :checked="allTracksSelected" :disabled="totalTracks === 0" @change="toggleAllTracks" />
            <span>{{ t.selectAllTracks }}</span>
          </label>
          <label v-for="track in result.prediction.tracks" :key="track.index" class="job-track-option">
            <input v-model="selectedTrackIndices" type="checkbox" :value="track.index" />
            <span>{{ trackName(track) }}</span>
          </label>
        </div>
      </details>
      <div v-if="selectedTracks.length" class="selected-track-list" :aria-label="t.selectedSamples">
        <span v-for="track in selectedTracks" :key="track.index" class="selected-track-chip">
          {{ trackName(track) }}
          <button type="button" :aria-label="t.removeSample(trackName(track))" @click="removeTrack(track.index)">×</button>
        </span>
      </div>
      <p v-if="!selectedTracks.length" class="muted track-empty">{{ t.noTracksSelected }}</p>
      <p v-else class="muted track-guide"><span class="track-guide-icon" aria-hidden="true">ⓘ</span>{{ t.trackInteractionHint }}</p>
      <div v-if="selectedTracks.length" class="individual-track-list">
        <TrackSignalChart v-for="track in selectedTracks" :key="track.index" :track="track" :num-bins="result.prediction.num_bins" :color="trackColor(track.index)" />
      </div>
    </template>
  </section>
</template>
