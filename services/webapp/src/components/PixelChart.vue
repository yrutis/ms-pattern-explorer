<template>
  <div>
    <v-alert v-if="error" type="error" variant="tonal" class="ma-4">{{ error }}</v-alert>
    <v-row v-else-if="isLoading" no-gutters class="mb-0">
      <div class="loading-spinner-container">
        <div class="loading-spinner-location">
          <v-progress-circular indeterminate color="indigo" class="loading-spinner"> </v-progress-circular>
        </div>
      </div>
    </v-row>
    <div :style="isLoading ? { visibility: 'hidden' } : {}">
      <!-- below one day the dates and weather icons form a column of their own next to the heatmap -->
      <v-container v-if="currentGranularityLevel < 4">
        <v-row>
          <v-col md="2"></v-col>
          <v-col md="10">
            <v-row class="align-center justify-center">
              <h4>Overview of Individual {{ $props.patientId }} for Month: {{ $props.month }}</h4>
            </v-row>
          </v-col>
        </v-row>
        <v-row>
          <v-col md="12" class="pt-2">
            <div class="pixel-chart-area">
              <!-- weather and date of every day, placed on the rows of the heatmap -->
              <div class="day-labels" :style="{ marginBottom: plotMargin.b + 'px' }">
                <div v-for="day in days" :key="day.label" class="day-label" :style="{ top: day.top }">
                  <v-icon
                    v-if="day.weather"
                    class="day-label-icon"
                    :color="day.weather.color"
                    :title="day.weather.label"
                  >
                    {{ day.weather.icon }}
                  </v-icon>
                  <span v-else class="day-label-icon"></span>
                  <span :class="{ 'font-weight-bold': day.weekend }">{{ day.label }}</span>
                </div>
              </div>
              <div id="pixelChart" class="pixel-chart-plot"></div>
            </div>
          </v-col>
        </v-row>
      </v-container>
      <!-- use y-axis as from plotly for gran =4 -->
      <v-container v-else>
        <v-row>
          <v-col md="2"></v-col>
          <v-col md="10">
            <v-row class="align-center justify-center">
              <h4>Overview of Individual {{ $props.patientId }}</h4>
            </v-row>
          </v-col>
        </v-row>

        <v-row>
          <v-col md="12" class="pt-2">
            <div style="height: 90vh">
              <div id="pixelChart" style="height: inherit"></div>
            </div>
          </v-col>
        </v-row>
      </v-container>
    </div>
  </div>
</template>

<script>
import { mapStores } from 'pinia'
import Plotly from 'plotly.js-cartesian-dist-min'

import { range } from '../range'

import { stampAt, startsOf } from '../sequenceStarts'
import { usePixelChartStore } from '../stores/pixelChart'

// The y axis runs from Y_START to (number of rows + Y_END_EXTRA), so that the black frames of the selected
// sequences never change its range. The day labels use the same numbers to sit exactly on the rows.
const Y_START = 0.3
const Y_END_EXTRA = 0.7

export default {
  name: 'PixelChart',
  props: {
    patientId: { type: Number, required: true },
    month: { type: Number, required: true },
    seqLen: { type: Number, required: true },
    windowSize: { type: Number, required: true },
    granularityLevel: { type: Number, required: true },
    // what to frame: { cell } of the Pattern Explorer, or { patientId, starts } of a similar pattern
    selection: { type: Object, default: null },
    attribute: { type: String, required: true },
    norm: { type: String, required: true },
    autoColorScale: { type: Boolean, required: true },
  },

  data: () => ({
    currentGranularityLevel: null,
    isLoading: true,
    // why the chart could not be loaded
    error: null,
    pixelChartData: {
      weatherIcons: null,
    },
    myPlot: null,
    // set when Vue removes this chart, e.g. for a newer one: a late answer must not draw into the newer chart
    unmounted: false,
    plotMargin: { t: 0, b: 42 },
    plotConfig: {
      responsive: true,
      displayModeBar: false,
    },
  }),
  computed: {
    ...mapStores(usePixelChartStore),
    days() {
      // one entry per row of the heatmap, below one day: date, weather and vertical position
      const labels = this.pixelChartData.yText || []
      return labels.map((label, index) => ({
        label,
        weekend: label.startsWith('Sat') || label.startsWith('Sun'),
        // center of row index + 1, as a share of the plot area
        top: ((index + 1 - Y_START) / (labels.length + Y_END_EXTRA - Y_START)) * 100 + '%',
        weather: this.weatherIcon(this.pixelChartData.weatherIcons[index]),
      }))
    },
    trace() {
      // "Colorscale over all Individuals": draw every person with the value range of everyone
      const shared = this.$props.autoColorScale ? this.pixelChartData.valueRange : null
      return {
        type: 'heatmap',
        showscale: true,
        zauto: !shared,
        zmin: shared ? shared[0] : undefined,
        zmax: shared ? shared[1] : undefined,
        colorbar: {
          x: 1,
          y: 0.9,
          len: 0.2,
          thickness: 15,
        },
        z: this.pixelChartData.notSelected.data,
        x: range(0, this.pixelChartData.notSelected.data[0].length),
        y: range(1, this.pixelChartData.notSelected.data.length + 1),
        hovertemplate: this.$props.attribute + ': %{z}' + '<br>%{x}<br>' + '%{y}' + '<extra></extra>',
      }
    },
  },
  mounted() {
    this.loadData()
    this.currentGranularityLevel = this.$props.granularityLevel
  },
  beforeUnmount() {
    this.unmounted = true
  },
  methods: {
    weatherIcon(code) {
      // the backend sends OpenWeather icon codes such as '01d' or '10n', and null for a day without weather
      if (!code) {
        return null
      }
      const night = String(code).endsWith('n')
      const icons = {
        '01': night
          ? ['mdi-weather-night', 'blue-grey-darken-1', 'clear']
          : ['mdi-weather-sunny', 'amber-darken-2', 'clear'],
        '02': night
          ? ['mdi-weather-night-partly-cloudy', 'blue-grey-darken-1', 'few clouds']
          : ['mdi-weather-partly-cloudy', 'amber-darken-1', 'few clouds'],
        '03': ['mdi-weather-cloudy', 'grey', 'scattered clouds'],
        '04': ['mdi-weather-cloudy', 'grey-darken-1', 'broken clouds'],
        '09': ['mdi-weather-pouring', 'blue-darken-1', 'shower rain'],
        10: ['mdi-weather-rainy', 'blue', 'rain'],
        11: ['mdi-weather-lightning-rainy', 'deep-purple', 'thunderstorm'],
        13: ['mdi-weather-snowy', 'light-blue', 'snow'],
        50: ['mdi-weather-fog', 'grey-lighten-1', 'mist'],
      }
      const [icon, color, label] = icons[String(code).slice(0, 2)] || ['mdi-help-circle-outline', 'grey', 'unknown']
      return { icon, color, label }
    },
    selectedStarts() {
      // start times of the sequences to frame: those of the selected cell of the Pattern Explorer for the
      // person shown here, or the one of the chosen similar pattern if it is of this person
      const selection = this.$props.selection
      let starts = null
      if (selection?.cell && this.pixelChartStore.sequenceStarts) {
        starts = startsOf(this.pixelChartStore.sequenceStarts, selection.cell, String(this.$props.patientId))
      } else if (selection?.starts && selection.patientId === this.$props.patientId) {
        starts = selection.starts
      }
      // below one day the chart shows one month; starts in other months need not be sent
      if (starts && this.$props.granularityLevel < 4) {
        starts = starts.filter((start) => Number(start.slice(5, 7)) === this.$props.month)
      }
      return starts
    },
    async loadData() {
      // construct args object with parameters for api request
      const args = {}
      args['patientId'] = this.$props.patientId
      args['month'] = this.$props.month
      args['seqLen'] = this.$props.seqLen
      args['windowSize'] = this.$props.windowSize
      args['granularityLevel'] = this.$props.granularityLevel
      args['selectedStarts'] = this.selectedStarts()
      args['attribute'] = this.$props.attribute
      args['norm'] = this.$props.norm

      // call api and await response
      let pixelChartData
      try {
        pixelChartData = await this.pixelChartStore.loadData(args)
      } catch (error) {
        console.error(error)
        this.error = error.message
        return
      }
      if (this.unmounted) {
        return
      }
      this.pixelChartData = pixelChartData

      // draw plot
      this.drawPlot()
      this.isLoading = false
    },
    createLayout() {
      // one tick per hour; below one day the left margin leaves room for the upright label "0" of the first
      // column, which Plotly would hide where it reaches past the chart
      var step
      var marginLeft
      if (this.$props.granularityLevel === 1) {
        step = 60
        marginLeft = 10
      }
      if (this.$props.granularityLevel === 2) {
        step = 4
        marginLeft = 10
      }
      if (this.$props.granularityLevel === 3) {
        step = 1
        marginLeft = 10
      }
      if (this.$props.granularityLevel === 4) {
        step = 1
        marginLeft = 100
      }
      var layout = {
        margin: {
          l: marginLeft,
          r: 0,
          b: this.plotMargin.b,
          t: this.plotMargin.t,
          pad: 0,
        },
        orientation: 'h',
        showlegend: false,
        xaxis: {
          tickvals: range(0, this.pixelChartData.notSelected.data[0].length, step),
          ticktext: this.pixelChartData.xText,
          // the columns, also when a frame would reach further
          range: [-0.5, this.pixelChartData.notSelected.data[0].length - 0.5],
          // the zero line would cross the first column wherever a row is empty
          zeroline: false,
          // no zooming or panning: the chart is an overview, and the date column must stay on its rows
          fixedrange: true,
        },
        yaxis: {
          // reversed, so that the first day is on top
          range: [this.pixelChartData.yText.length + Y_END_EXTRA, Y_START],
          tickvals: range(1, this.pixelChartData.notSelected.data.length + 1),
          ticktext: this.pixelChartData.yText,
          // below one day the column next to the heatmap shows the dates
          showticklabels: this.$props.granularityLevel === 4,
          zeroline: false,
          fixedrange: true,
        },
      }
      return layout
    },
    drawLine(x, y) {
      // a black frame around the cells of a sequence that starts in column x (from 0) of row y (from 1).
      // A sequence that runs past the end of a row continues at the start of the next one: one frame part per row.
      const width = this.pixelChartData.notSelected.data[0].length
      const lastRow = this.pixelChartData.notSelected.data.length
      const xs = []
      const ys = []
      const edge = (x0, x1, y0, y1) => {
        xs.push(x0, x1, null)
        ys.push(y0, y1, null)
      }
      let remaining = this.$props.seqLen
      for (let row = y, column = x; remaining > 0 && row <= lastRow; row++, column = 0) {
        const length = Math.min(remaining, width - column)
        const [left, right, top, bottom] = [column - 0.5, column + length - 0.5, row - 0.5, row + 0.5]
        edge(left, right, top, top)
        edge(left, right, bottom, bottom)
        if (row === y) {
          edge(left, left, top, bottom)
        }
        remaining -= length
        if (remaining === 0 || row === lastRow) {
          edge(right, right, top, bottom)
        }
      }
      return { mode: 'lines', x: xs, y: ys, line: { width: 5, color: 'black' }, hoverinfo: 'skip' }
    },

    onPlotlyClick() {
      var myPlot = document.getElementById('pixelChart')
      myPlot.on('plotly_click', (data) => {
        var x = data.points[0].x
        var y = data.points[0].y
        var line = this.drawLine(x, y)

        // the values of the sequence: it continues in the next rows, and after the last row it stays shorter
        var seq = this.pixelChartData.notSelected.data
          .slice(y - 1)
          .flat()
          .slice(x, x + this.$props.seqLen)

        // the values of the selected sequence for the similar-pattern search, its start for the Pattern Explorer
        this.pixelChartStore.changeSelectedPattern(seq)
        this.pixelChartStore.changeSelectedStart({
          patientId: this.$props.patientId,
          stamp: stampAt(this.pixelChartData.rowStarts, this.pixelChartData.stepMinutes, y, x),
        })

        var update = [this.trace, line]

        var layout = this.createLayout()

        // update plot with the lines
        Plotly.newPlot('pixelChart', update, layout, this.plotConfig)
        this.onPlotlyClick()
      })
    },

    drawPlot() {
      var layout = this.createLayout()
      var config = this.plotConfig

      if (this.pixelChartData.selectedXY) {
        var allLines = []
        var line
        for (var i = 0; i < this.pixelChartData.selectedXY.first_y.length; i++) {
          if (this.$props.granularityLevel < 4) {
            // offset by 1
            line = this.drawLine(
              this.pixelChartData.selectedXY.first_x[i] - 1,
              this.pixelChartData.selectedXY.first_y[i],
            )
          } else {
            line = this.drawLine(this.pixelChartData.selectedXY.first_x[i], this.pixelChartData.selectedXY.first_y[i])
          }
          allLines.push(line)
        }
        const trace = [this.trace]
        var data = [...trace, ...allLines]

        Plotly.newPlot('pixelChart', data, layout, config)
        this.onPlotlyClick()
      } else {
        Plotly.newPlot('pixelChart', [this.trace], layout, config)
        this.onPlotlyClick()
      }
    },
  },
}
</script>

<style scoped>
/* in Vuetify's override layer, so its utility classes (pa-0, mt-3, ...) still win, as in Vuetify 2 */
@layer vuetify-overrides {
  .loading-spinner-container {
    width: 100%;
    height: 90vh;
    position: relative;
  }

  .loading-spinner-location {
    height: 100px;
    width: 100px;
    /* Center vertically and horizontally */
    position: absolute;
    top: 50%;
    left: 50%;
    margin: -50px 0 0 -50px; /* Apply negative top and left margins to truly center the element */
  }

  .loading-spinner {
    position: inherit;
    top: 50%;
    left: 50%;
    height: 100px !important;
    width: 100px !important;
    margin: -50px 0 0 -50px;
  }

  .pixel-chart-area {
    display: flex;
    height: 90vh;
  }

  /* as high as the plot area of the heatmap: the bottom margin is set from plotMargin */
  .day-labels {
    position: relative;
    flex: none;
    width: 112px;
  }

  .day-label {
    position: absolute;
    left: 0;
    display: flex;
    align-items: center;
    gap: 6px;
    transform: translateY(-50%);
    font-size: 13px;
    line-height: 1;
    white-space: nowrap;
  }

  .day-label-icon {
    width: 2.4vh;
    font-size: 2.4vh;
  }

  .pixel-chart-plot {
    flex: 1;
    min-width: 0;
    height: 100%;
  }
}
</style>
