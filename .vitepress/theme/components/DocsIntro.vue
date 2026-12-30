<script setup lang="ts">
import HomeIcon, { type IconName } from './HomeIcon.vue'

/** Buttons and project badges at the top of the introduction pages */
const props = defineProps<{
  links: { text: string; href: string; icon: IconName }[]
  /** Docker tag that the image badges are about */
  image: string
}>()

const REPO = 'static-web-server/static-web-server'
const HUB = 'https://hub.docker.com/r/joseluisq/static-web-server'
const DOCKER = 'joseluisq/static-web-server'

const BADGES = [
  { alt: 'CI status', href: `https://github.com/${REPO}/actions/workflows/devel.yml`, src: `github/actions/workflow/status/${REPO}/devel.yml?branch=master&label=devel&` },
  { alt: 'Docker image version', href: HUB, src: `docker/v/${DOCKER}/${props.image}?` },
  { alt: 'Docker image size', href: `${HUB}/tags`, src: `docker/image-size/${DOCKER}/${props.image}?` },
  { alt: 'Docker image pulls', href: HUB, src: `docker/pulls/${DOCKER}?` },
  { alt: 'Crates.io version', href: 'https://crates.io/crates/static-web-server', src: 'crates/v/static-web-server?' },
  { alt: 'docs.rs status', href: 'https://docs.rs/static-web-server', src: 'docsrs/static-web-server/latest?label=docs.rs&' },
  { alt: 'License', href: `https://github.com/${REPO}/blob/master/LICENSE-APACHE`, src: 'crates/l/static-web-server?' },
  { alt: 'Discord', href: 'https://discord.gg/VWvtZeWAA7', src: 'discord/1086203405225164842?label=discord&' },
]
</script>

<template>
  <div class="sws-intro">
    <div class="sws-actions">
      <a
        v-for="({ text, href, icon }, i) in links"
        :key="href"
        class="sws-btn"
        :class="i ? 'sws-btn-ghost' : 'sws-btn-primary'"
        :href="href"
      ><HomeIcon :name="icon" />{{ text }}</a>
    </div>
    <div class="sws-badges">
      <a v-for="{ alt, href, src } in BADGES" :key="alt" :href="href" target="_blank" rel="noopener">
        <img :src="`https://img.shields.io/${src}style=flat&labelColor=3a3a3a&color=5c5c5c`" :alt="alt" height="20" />
      </a>
    </div>
  </div>
</template>
