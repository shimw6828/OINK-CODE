<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useLanguage } from '../composables/useLanguage.js'
import PredictionTabs from '../components/PredictionTabs.vue'
import FastaUpload from '../components/FastaUpload.vue'
import { submitJob } from '../data/jobs.js'
import { basesFromFasta, maxCustomBases, minCustomBases } from '../data/quickStart.js'

const { language, t } = useLanguage()
const router = useRouter()
const slides = [
  { image: '/images/test_image_1.png', zh: '测试图片 1', en: 'Test image 1' },
  { image: '/images/test_image_2.png', zh: '测试图片 2', en: 'Test image 2' },
]
const slideIndex = ref(0)
const demoSequence = ref('')
const exampleFastaUrl = `${import.meta.env.BASE_URL}examples/Example.fa`
const inputError = ref('')
const uploadedFileName = ref('')
const isUploading = ref(false)
const isSubmitting = ref(false)
const customLength = computed(() => basesFromFasta(demoSequence.value).length)
let timer

async function runDemo() {
  inputError.value = ''
  const input = demoSequence.value.trim()
  const bases = basesFromFasta(input)
  const records = input.split(/\r?\n/).filter((line) => line.trim().startsWith('>'))

  if (records.length > 1 || !bases || !/^[ACGTN]+$/.test(bases)) {
    inputError.value = 'invalidSequence'
    return
  }

  if (bases.length <= minCustomBases || bases.length >= maxCustomBases) {
    inputError.value = 'sequenceLengthError'
    return
  }

  isSubmitting.value = true
  try {
    const job = await submitJob(input)
    await router.push({ name: 'job-wait', params: { jobId: job.job_id } })
  } catch {
    inputError.value = 'jobSubmitError'
  } finally {
    isSubmitting.value = false
  }
}

function onSequenceInput() {
  inputError.value = ''
  uploadedFileName.value = ''
}

async function loadFastaFile(file) {
  if (!file) return
  inputError.value = ''
  if (!/\.(fa|fasta)$/i.test(file.name)) {
    inputError.value = 'fileTypeError'
    return
  }
  isUploading.value = true
  try {
    const content = await file.text()
    if (!content.trim()) {
      inputError.value = 'invalidSequence'
      return
    }
    demoSequence.value = content
    uploadedFileName.value = file.name
  } catch {
    inputError.value = 'fileReadError'
  } finally {
    isUploading.value = false
  }
}

function next() { slideIndex.value = (slideIndex.value + 1) % slides.length }
function previous() { slideIndex.value = (slideIndex.value - 1 + slides.length) % slides.length }
function stop() { if (timer) clearInterval(timer) }
function start() { stop(); timer = setInterval(next, 4000) }

onMounted(start)
onUnmounted(stop)
</script>

<template>
  <section class="hero">
    <h1>{{ t.heroTitle }}</h1>
    <p>{{ t.heroDescription }}</p>
  </section>

  <PredictionTabs>
    <p class="demo-hint"><span class="info-icon" aria-hidden="true">i</span>{{ t.quickHint }}</p>
    <p id="quick-sequence-length" class="demo-length-hint">{{ t.quickLengthHint }}</p>
    <div class="demo-input-row">
      <textarea v-model="demoSequence" class="demo-sequence" spellcheck="false" :aria-label="t.quickSequenceLabel" aria-describedby="quick-sequence-length" @input="onSequenceInput"></textarea>
      <button class="button button-primary demo-go" type="button" :disabled="isUploading || isSubmitting" @click="runDemo">{{ isSubmitting ? t.submitting : 'GO' }}</button>
    </div>
    <FastaUpload input-id="quick-fasta-file" :file-name="uploadedFileName" :busy="isUploading" @file="loadFastaFile" @error="inputError = $event" />
    <a class="quick-example-download" :href="exampleFastaUrl" download="Example.fa">{{ t.downloadExampleFasta }}</a>
    <p v-if="demoSequence.trim()" class="demo-sequence-count">{{ t.sequenceCount(customLength) }}</p>
    <p v-if="inputError" class="status-message" role="alert">{{ t[inputError] }}</p>
  </PredictionTabs>

  <section class="showcase" :aria-label="t.images">
    <div class="carousel" @mouseenter="stop" @mouseleave="start">
      <button class="carousel-arrow" type="button" :aria-label="t.previousImage" @click="previous">‹</button>
      <figure><img :src="slides[slideIndex].image" :alt="language === 'zh' ? slides[slideIndex].zh : slides[slideIndex].en" /></figure>
      <button class="carousel-arrow" type="button" :aria-label="t.nextImage" @click="next">›</button>
    </div>
    <div class="carousel-dots"><button v-for="(_, index) in slides" :key="index" type="button" :class="{ active: slideIndex === index }" :aria-label="t.imageNumber(index + 1)" @click="slideIndex = index"></button></div>
  </section>
</template>
