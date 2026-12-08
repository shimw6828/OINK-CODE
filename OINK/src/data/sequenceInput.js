// Count bases without creating another copy of a potentially large FASTA sequence.
export function countSingleFastaBases(text) {
  let count = 0
  let atLineStart = true
  let inHeader = false
  let hasHeader = false

  for (let index = 0; index < text.length; index += 1) {
    const code = text.charCodeAt(index)
    if (code === 10 || code === 13) {
      atLineStart = true
      inHeader = false
      continue
    }
    if (inHeader) continue
    if (code === 32 || code === 9) continue
    if (code === 62 && atLineStart) {
      if (hasHeader || count > 0) return null
      hasHeader = true
      inHeader = true
      atLineStart = false
      continue
    }
    atLineStart = false
    if (code === 65 || code === 67 || code === 71 || code === 84 || code === 78 ||
        code === 97 || code === 99 || code === 103 || code === 116 || code === 110) {
      count += 1
    } else {
      return null
    }
  }

  return count || null
}
