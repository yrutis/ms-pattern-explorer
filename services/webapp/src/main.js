import '@fontsource/roboto/100.css'
import '@fontsource/roboto/300.css'
import '@fontsource/roboto/400.css'
import '@fontsource/roboto/500.css'
import '@fontsource/roboto/700.css'
import '@fontsource/roboto/900.css'
import '@mdi/font/css/materialdesignicons.css'

// Vuetify first: its styles declare the order of the CSS layers, which the
// component styles and legacy.css rely on
import vuetify from './plugins/vuetify'
import './styles/legacy.css'

import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'

createApp(App).use(createPinia()).use(vuetify).mount('#app')
