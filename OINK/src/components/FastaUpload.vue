<script setup>
import { ref } from 'vue'
import { useLanguage } from '../composables/useLanguage.js'

const props = defineProps({
  inputId: { type: String, required: true },
  fileName: { type: String, default: '' },
  helpText: { type: String, default: '' },
  busy: { type: Boolean, default: false },
})

const emit = defineEmits(['file', 'error'])
const { t } = useLanguage()
const dragDepth = ref(0)

function onFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (file) emit('file', file)
}

function onDragEnter() { dragDepth.value += 1 }
function onDragLeave() { dragDepth.value = Math.max(0, dragDepth.value - 1) }
function onDrop(event) {
  dragDepth.value = 0
  if (props.busy) return
  const files = event.dataTransfer?.files
  if (!files?.length) return
  if (files.length !== 1) {
    emit('error', 'singleFileError')
    return
  }
  emit('file', files[0])
}
</script>

<template>
  <div class="demo-upload-card" :class="{ 'is-dragging': dragDepth > 0 }" @dragenter.prevent="onDragEnter" @dragover.prevent @dragleave.prevent="onDragLeave" @drop.prevent="onDrop">
    <input :id="inputId" class="demo-file-input" type="file" accept=".fa,.fasta" :disabled="busy" @change="onFileChange" />
    <label class="demo-upload-label" :for="inputId">
      <span class="demo-upload-icon" aria-hidden="true">↑</span>
      <span class="demo-upload-copy"><strong>{{ dragDepth > 0 ? t.dropFasta : t.uploadFasta }}</strong><small>{{ fileName || helpText || t.uploadFastaHelp }}</small></span>
      <span class="demo-upload-action">{{ t.chooseFile }}</span>
    </label>
  </div>
</template>
