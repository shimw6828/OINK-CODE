<script setup>
import { computed, ref, shallowRef } from 'vue'
import { useRouter } from 'vue-router'
import SampleSelector from './SampleSelector.vue'
import FastaUpload from './FastaUpload.vue'
import { useLanguage } from '../composables/useLanguage.js'
import { countSingleFastaBases } from '../data/sequenceInput.js'
import { submitHiCJob, submitTrackJob } from '../data/jobs.js'

const minTrackBases = 32_768
const maxTrackBases = 10_000_000
const hicInputBases = 1_048_576
const maxTrackFileBytes = 10 * 1024 * 1024
const hicExampleUrl = `${import.meta.env.BASE_URL}examples/Hic_Example.fa`

const props = defineProps({ type: { type: String, required: true } })
const sequenceText = ref('')
const uploadedFile = shallowRef(null)
const uploadedLength = ref(0)
const uploadError = ref('')
const isLoadingFile = ref(false)
const isSubmitting = ref(false)
const selectedSamples = ref([])
const isTrack = computed(() => props.type === 'track')
const hasInvalidLength = (length) => isTrack.value
  ? length <= minTrackBases || length >= maxTrackBases
  : length !== hicInputBases
const { t } = useLanguage()
const router = useRouter()
const feedback = ref({ kind: '', bp: 0, count: 0 })
const message = computed(() => {
  if (feedback.value.kind === 'invalid') return t.value.invalidSequence
  if (feedback.value.kind === 'length') return isTrack.value ? t.value.trackSequenceLengthError : t.value.hicSequenceLengthError
  if (feedback.value.kind === 'missing') return t.value.missingSample
  if (feedback.value.kind === 'submitError') return t.value.jobSubmitError
  if (feedback.value.kind === 'fileSize') return t.value.trackFileSizeError
  if (feedback.value.kind === 'prepared') return t.value.prepared(feedback.value.bp, feedback.value.count)
  return ''
})

async function submit() {
  if (isLoadingFile.value || isSubmitting.value) return
  let length
  length = uploadedFile.value ? uploadedLength.value : countSingleFastaBases(sequenceText.value)
  if (!length) {
    feedback.value = { kind: 'invalid' }
  } else if (hasInvalidLength(length)) {
    feedback.value = { kind: 'length' }
  } else if (selectedSamples.value.length === 0) {
    feedback.value = { kind: 'missing' }
  } else {
    const file = uploadedFile.value || new File([sequenceText.value], 'sequence.fa', { type: 'text/plain' })
    if (file.size >= maxTrackFileBytes) {
      feedback.value = { kind: 'fileSize' }
      return
    }
    isSubmitting.value = true
    feedback.value = { kind: '' }
    try {
      const job = isTrack.value
        ? await submitTrackJob(file, selectedSamples.value)
        : await submitHiCJob(file, selectedSamples.value)
      await router.push({ name: 'job-wait', params: { jobId: job.job_id } })
    } catch {
      feedback.value = { kind: 'submitError' }
    } finally {
      isSubmitting.value = false
    }
  }
}

async function loadFastaFile(file) {
  if (!file || isLoadingFile.value) return
  uploadError.value = ''
  feedback.value = { kind: '' }
  if (!/\.(fa|fasta)$/i.test(file.name)) {
    uploadError.value = 'fileTypeError'
    return
  }
  if (file.size >= maxTrackFileBytes) {
    uploadError.value = 'trackFileSizeError'
    return
  }
  isLoadingFile.value = true
  try {
    const length = countSingleFastaBases(await file.text())
    if (!length) {
      uploadError.value = 'invalidSequence'
    } else if (hasInvalidLength(length)) {
      uploadError.value = isTrack.value ? 'trackSequenceLengthError' : 'hicSequenceLengthError'
    } else {
      uploadedFile.value = file
      uploadedLength.value = length
    }
  } catch {
    uploadError.value = 'fileReadError'
  } finally {
    isLoadingFile.value = false
  }
}

function removeUploadedFile() {
  uploadedFile.value = null
  uploadedLength.value = 0
  uploadError.value = ''
  feedback.value = { kind: '' }
}
</script>

<template>
  <section class="prediction-form">
    <h1>{{ isTrack ? t.trackTitle : t.threeDTitle }}</h1>
    <p class="muted page-intro">{{ isTrack ? t.trackIntro : t.threeDIntro }}</p>
    <div class="form-group">
      <label :for="uploadedFile ? 'track-fasta-file' : 'sequence'">{{ t.sequenceLabel }}</label>
      <p id="track-sequence-length" class="muted track-length-hint">{{ isTrack ? t.trackLengthHint : t.hicLengthHint }}</p>
      <div v-if="uploadedFile" class="track-file-selection">
        <span>{{ t.sequenceCount(uploadedLength) }}</span>
        <button type="button" @click="removeUploadedFile">{{ t.removeFile }}</button>
      </div>
      <textarea v-else id="sequence" v-model="sequenceText" rows="7" spellcheck="false" aria-describedby="track-sequence-length" placeholder=">Genome_Region_1&#10;ATGCGATCGATCGATC..." @input="feedback = { kind: '' }"></textarea>
      <FastaUpload input-id="track-fasta-file" :file-name="uploadedFile?.name || ''" :help-text="t.trackUploadHelp" :busy="isLoadingFile" @file="loadFastaFile" @error="uploadError = $event" />
      <a v-if="!isTrack" class="quick-example-download" :href="hicExampleUrl" download="Hic_Example.fa">{{ t.downloadHiCExampleFasta }}</a>
      <p v-if="isLoadingFile" class="demo-sequence-count" role="status">{{ t.readingFile }}</p>
      <p v-if="uploadError" class="status-message" role="alert">{{ t[uploadError] }}</p>
    </div>
    <div class="form-group">
      <label>{{ isTrack ? t.sampleLabel : t.hicTissueLabel }}</label>
      <SampleSelector v-model="selectedSamples" :type="type" />
    </div>
    <button class="button button-primary" type="button" :disabled="isLoadingFile || isSubmitting" @click="submit">{{ isSubmitting ? t.submitting : t.submitPrediction }}</button>
    <p v-if="message" class="status-message" role="status">{{ message }}</p>
  </section>
</template>
