<script setup>
import { computed, ref, watch } from 'vue'
import { samplesFor, tissues } from '../data/samples.js'
import { useLanguage } from '../composables/useLanguage.js'

const props = defineProps({ modelValue: { type: Array, required: true }, type: { type: String, required: true } })
const emit = defineEmits(['update:modelValue'])
const { language, t } = useLanguage()

const open = ref(false)
const tissue = ref('Cerebellum')
const draft = ref([])
const available = computed(() => samplesFor(tissue.value, props.type))
const hicTissues = computed(() => tissues.map((item) => ({ ...item, value: samplesFor(item.name, 'three-d')[0] })))
const allHiCSelected = computed(() => hicTissues.value.every((item) => draft.value.includes(item.value)))
const selectedTissue = computed(() => tissues.find((item) => item.name === tissue.value))
function tissueName(name) { return props.type === 'three-d' && name === 'Intestinal' ? 'Intestine' : name }
function toggleAllHiC() { draft.value = allHiCSelected.value ? [] : hicTissues.value.map((item) => item.value) }

watch(open, (isOpen) => {
  if (isOpen) draft.value = [...props.modelValue]
})

function confirm() {
  emit('update:modelValue', [...draft.value])
  open.value = false
}

function remove(sample) {
  emit('update:modelValue', props.modelValue.filter((item) => item !== sample))
}
</script>

<template>
  <div>
    <button class="button button-secondary" type="button" @click="open = true">
      {{ type === 'three-d' ? t.selectHiCTissues(modelValue.length) : t.selectSamples(modelValue.length) }}
    </button>
    <div class="selected-tags">
      <span v-if="!modelValue.length" class="muted">{{ type === 'three-d' ? t.noHiCTissues : t.noSamples }}</span>
      <span v-for="sample in modelValue" :key="sample" class="tag">
        {{ sample }} <button type="button" :aria-label="t.removeSample(sample)" @click="remove(sample)">×</button>
      </span>
    </div>

    <Teleport to="body">
      <div v-if="open" class="modal-overlay" @click.self="open = false">
        <div class="sample-dialog" :class="{ 'hic-dialog': type === 'three-d' }" role="dialog" aria-modal="true" aria-labelledby="sample-title">
          <div class="dialog-header">
            <h2 id="sample-title">{{ t.selectTissueAnd(type) }}</h2>
            <button type="button" class="icon-button" :aria-label="t.close" @click="open = false">×</button>
          </div>
          <div v-if="type === 'three-d'" class="hic-tissue-picker">
            <p class="muted">{{ t.breedAndTime }}</p>
            <label class="hic-tissue-all"><input type="checkbox" :checked="allHiCSelected" @change="toggleAllHiC" /> {{ t.selectAllTracks }}</label>
            <div class="hic-tissue-options">
              <label v-for="item in hicTissues" :key="item.value" class="hic-tissue-option" :class="{ selected: draft.includes(item.value) }">
                <input v-model="draft" type="checkbox" :value="item.value" />
                <span>{{ language === 'zh' ? `${item.nameCn} (${item.value})` : item.value }}</span>
              </label>
            </div>
          </div>
          <div v-else class="dialog-content">
            <div class="tissue-list" :aria-label="t.tissue">
              <button v-for="item in tissues" :key="item.name" type="button"
                :class="{ active: tissue === item.name }" @click="tissue = item.name">
                {{ language === 'zh' ? `${item.nameCn} (${tissueName(item.name)})` : tissueName(item.name) }}
              </button>
            </div>
            <div class="assay-list">
              <h3>{{ language === 'zh' ? `${selectedTissue.nameCn} (${tissueName(selectedTissue.name)})` : tissueName(selectedTissue.name) }}</h3>
              <p class="muted">{{ t.breedAndTime }}</p>
              <label v-for="sample in available" :key="sample" class="sample-option">
                <input v-model="draft" type="checkbox" :value="sample" /> {{ sample }}
              </label>
            </div>
          </div>
          <div class="dialog-footer">
            <p>{{ t.selectedAcrossTissues(draft.length) }}</p>
            <div class="dialog-actions">
              <button class="button button-secondary" type="button" @click="open = false">{{ t.cancel }}</button>
              <button class="button button-primary" type="button" @click="confirm">{{ t.confirmSelection }}</button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>
