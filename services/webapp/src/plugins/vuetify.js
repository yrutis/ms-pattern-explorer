import 'vuetify/styles'
import { createVuetify } from 'vuetify'

export default createVuetify({
  theme: {
    // Vuetify 4 follows the system setting by default; the charts are drawn for a light background
    defaultTheme: 'light',
    themes: {
      // the primary color of Vuetify 2, which the original design used
      light: { colors: { primary: '#1976D2' } },
    },
  },
  // keep the look of the original design (Vuetify 2)
  defaults: {
    VBtn: { class: 'text-uppercase' },
    VCheckbox: { color: 'primary', density: 'compact' },
    VSelect: { color: 'primary', variant: 'underlined' },
    VSlider: { color: 'primary' },
    VTabs: { color: 'primary' },
  },
})
