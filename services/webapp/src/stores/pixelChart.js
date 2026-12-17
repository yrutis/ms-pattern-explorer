import { defineStore } from 'pinia'

import { parseField, request } from '../api'

export const usePixelChartStore = defineStore('pixelChart', {
  state: () => ({
    pixelChartData: {
      weatherIcons: [],
      notSelected: { data: [] },
      selectedXY: null,
      xText: [],
      yText: [],
      valueRange: null,
      rowStarts: [],
      stepMinutes: null,
    },
    // values of the sequence selected in the pixel chart or in the list of similar patterns
    selectedPattern: null,
    // where the sequence selected in the pixel chart starts: { patientId, stamp }
    selectedStart: null,
    // where the sequences of every cell of the current Pattern Explorer start, to frame those of a selected cell
    sequenceStarts: null,
  }),
  actions: {
    changeSelectedPattern(selectedPattern) {
      this.selectedPattern = selectedPattern
    },

    changeSelectedStart(selectedStart) {
      this.selectedStart = selectedStart
    },

    changeSequenceStarts(sequenceStarts) {
      this.sequenceStarts = sequenceStarts
    },

    async loadData(args) {
      const query = new URLSearchParams({
        month: args.month,
        windowSize: args.windowSize,
        seqLen: args.seqLen,
        granularityLevel: args.granularityLevel,
        attribute: args.attribute,
        norm: args.norm,
      })
      const responseData = await request(`/pixelchart/${args.patientId}?${query}`, {
        method: 'POST',
        body: { starts: args.selectedStarts },
      })

      this.pixelChartData = {
        notSelected: { data: parseField(responseData.not_selected.values) },
        selectedXY: parseField(responseData.selected_x_y),
        weatherIcons: parseField(responseData.weather_icons),
        xText: parseField(responseData.x_text),
        yText: parseField(responseData.y_text),
        valueRange: responseData.value_range,
        rowStarts: responseData.row_starts,
        stepMinutes: responseData.step_minutes,
      }
      return this.pixelChartData
    },
  },
})
