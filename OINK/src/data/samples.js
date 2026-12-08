export const tissues = [
  ['Cerebellum', '小脑'], ['Cerebrum', '大脑'], ['Fat', '脂肪'],
  ['Heart', '心脏'], ['Intestinal', '肠道'], ['Kidney', '肾脏'],
  ['Liver', '肝脏'], ['Lung', '肺'], ['Muscle', '肌肉'],
  ['Pancreas', '胰腺'], ['Spleen', '脾脏'], ['Thymus', '胸腺'],
].map(([name, nameCn]) => ({ name, nameCn }))

export function samplesFor(tissue, type) {
  if (type === 'three-d') {
    return [tissue === 'Intestinal' ? 'Intestine' : tissue]
  }

  const assays = tissue === 'Pancreas'
    ? ['ATAC', 'H3K27ac', 'H3K4me3']
    : ['ATAC', 'H3K27ac', 'H3K4me3', 'RNA-seq-minus', 'RNA-seq-plus']
  return assays.map((assay) => `${assay}_LW_${tissue}`)
}
