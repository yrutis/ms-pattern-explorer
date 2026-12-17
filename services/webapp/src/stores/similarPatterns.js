import { defineStore } from 'pinia'

import { parseField, request } from '../api'

export const useSimilarPatternsStore = defineStore('similarPatterns', {
  state: () => ({
    similarPatterns: null,
    contextInfo: { morning: null, afternoon: null, evening: null, night: null },
    weekdayInfo: { Mon: null, Tue: null, Wed: null, Thu: null, Fri: null, Sat: null, Sun: null },
  }),
  actions: {
    async getSimilarPatterns(args) {
      const query = new URLSearchParams({
        windowSize: args.windowSize,
        seqLen: args.seqLen,
        granularityLevel: args.granularityLevel,
        norm: args.norm,
        attribute: args.attribute,
        showTop: args.showTop,
      })
      const responseData = await request(`/similarpatterns/${args.patientId}?${query}`, {
        method: 'POST',
        body: { patterns: args.selectedPattern, start: args.start },
      })

      this.similarPatterns = parseField(responseData.message)
      this.contextInfo = parseField(responseData.context_info)[0]
      this.weekdayInfo = parseField(responseData.week_day_info)[0]
    },
  },
})
