import { ref } from 'vue'

/** Selection and arrow key handling for a WAI-ARIA tab list. */
export function useTabs(count: number) {
  const active = ref(0)

  function onKeydown(event: KeyboardEvent) {
    const next = {
      ArrowRight: active.value + 1,
      ArrowDown: active.value + 1,
      ArrowLeft: active.value - 1,
      ArrowUp: active.value - 1,
      Home: 0,
      End: count - 1,
    }[event.key]
    if (next === undefined) return
    event.preventDefault()
    active.value = (next + count) % count
    const list = event.currentTarget as HTMLElement
    list.querySelectorAll<HTMLElement>('[role="tab"]')[active.value].focus()
  }

  return { active, onKeydown }
}
