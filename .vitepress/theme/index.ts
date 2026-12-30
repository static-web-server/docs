// https://vitepress.dev/guide/custom-theme
import { h } from 'vue'
import type { Theme } from 'vitepress'
// Geist is loaded in config.mts, so the bundled Inter files are not needed
import DefaultTheme from 'vitepress/theme-without-fonts'
import Home from './components/Home.vue'
import HomeNavItems from './components/HomeNavItems.vue'
import SearchVersionFilter from './components/SearchVersionFilter.vue'
import './styles/index.css'

export default {
  extends: DefaultTheme,
  Layout: () => {
    return h(DefaultTheme.Layout, null, {
      'nav-bar-content-before': () => h(HomeNavItems),
      'nav-screen-content-before': () => h(HomeNavItems, { screen: true }),
      'page-top': () => h(Home),
      'layout-top': () => h(SearchVersionFilter),
    })
  },
  enhanceApp({ app, router, siteData }) {
    // ...
  }
} satisfies Theme
