export const customSequenceStorageKey = 'oink-quick-start-sequence'

export function basesFromFasta(input) {
  return input.split(/\r?\n/)
    .filter((line) => !line.trim().startsWith('>'))
    .join('')
    .replace(/\s/g, '')
    .toUpperCase()
}

export const minCustomBases = 32_768
export const maxCustomBases = 200_000
