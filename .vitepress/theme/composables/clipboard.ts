import { onUnmounted, ref } from 'vue'

function legacyCopy(text: string) {
  const area = document.createElement('textarea')
  area.value = text
  area.setAttribute('readonly', '')
  area.style.cssText = 'position:fixed;left:-9999px'
  document.body.appendChild(area)
  area.select()
  const ok = document.execCommand('copy')
  area.remove()
  if (!ok) throw new Error('Copy was rejected')
}

/** Copies text and reports success for a moment, for the button to show. */
export function useClipboard(resetAfter = 1600) {
  const copied = ref(false)
  let timer: number | undefined

  async function copy(text: string) {
    try {
      // Missing outside secure contexts, for example on a LAN address
      if (navigator.clipboard) await navigator.clipboard.writeText(text)
      else legacyCopy(text)
    } catch (err) {
      console.error('Copy failed:', err)
      return
    }
    copied.value = true
    window.clearTimeout(timer)
    timer = window.setTimeout(() => (copied.value = false), resetAfter)
  }

  onUnmounted(() => window.clearTimeout(timer))

  return { copied, copy }
}
