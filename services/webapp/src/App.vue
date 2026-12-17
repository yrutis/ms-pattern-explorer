<template>
  <v-app>
    <v-app-bar color="indigo" density="compact" flat>
      <v-app-bar-title>MS Pattern Explorer</v-app-bar-title>
      <template v-if="demo" #append>
        <span class="demo-note">Demo with synthetic data, computed in your browser</span>
        <v-btn variant="text" href="https://doi.org/10.1093/jamia/ocae230" target="_blank" rel="noopener">
          Paper
        </v-btn>
        <v-btn variant="text" href="https://github.com/yrutis/ms-pattern-explorer" target="_blank" rel="noopener">
          Code
        </v-btn>
        <!-- written by the build (vite.config.js): the licenses of the packages in the app -->
        <v-btn variant="text" href="third-party-licenses.txt" target="_blank" rel="noopener"> Licenses </v-btn>
      </template>
    </v-app-bar>

    <v-main>
      <control-panel />
    </v-main>
  </v-app>
</template>

<script>
import { DEMO } from './api'
import ControlPanel from './components/ControlPanel.vue'

export default {
  name: 'App',
  components: { ControlPanel },
  data: () => ({
    // the demo has no backend and says so in the app bar
    demo: DEMO,
  }),
}
</script>

<style>
/* in Vuetify's override layer, so its utility classes (pa-0, mt-3, ...) still win, as in Vuetify 2 */
@layer vuetify-overrides {
  /* disable scrolling */
  html {
    scrollbar-width: none; /* For Firefox */
    -ms-overflow-style: none; /* For Internet Explorer and Edge */
  }

  html::-webkit-scrollbar {
    width: 0px; /* For Chrome, Safari, and Opera */
  }

  .demo-note {
    margin-right: 8px;
    font-size: 14px;
    opacity: 0.9;
  }
}
</style>
