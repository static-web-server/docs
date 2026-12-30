import { readFileSync } from 'node:fs'

const page = new URL('../../src/v3/download-install.md', import.meta.url)

declare const data: { version: string; date: string }
export { data }

/** Current v3 release, read from the page that the release workflow updates. */
export default {
  watch: ['../../src/v3/download-install.md'],
  load() {
    const [, version, day] = /Latest \*\*v(\S+?)\*\* release `([\d-]+)`/.exec(readFileSync(page, 'utf8')) ?? []
    if (!version) throw new Error('No v3 release version found in download-install.md')
    const date = new Date(day).toLocaleDateString('en-GB', { dateStyle: 'long', timeZone: 'UTC' })
    return { version, date }
  },
}
