import { readFileSync } from 'node:fs'

const page = new URL('../../src/v3/download-install.md', import.meta.url)

declare const data: { version: string }
export { data }

/** Current v3 release, read from the page that the release workflow updates. */
export default {
  watch: ['../../src/v3/download-install.md'],
  load() {
    const version = /Latest \*\*v(\S+?)\*\* release/.exec(readFileSync(page, 'utf8'))?.[1]
    if (!version) throw new Error('No v3 release version found in download-install.md')
    return { version }
  },
}
