<template>
  <div class="similar-pattern-container">
    <!-- loading spinner -->
    <v-row v-if="isLoading" no-gutters class="mb-0">
      <div class="loading-spinner-container">
        <div class="loading-spinner-location">
          <v-progress-circular indeterminate color="indigo" class="loading-spinner"> </v-progress-circular>
        </div>
      </div>
    </v-row>
    <!-- no pattern selected -->
    <div v-if="!isLoading && noPatternSelected">
      <v-row class="align-center justify-center pb-3 pt-3">
        <h4>Similar Pattern Finder</h4>
      </v-row>
      <v-container>
        <div class="no-pattern-selected-container">
          <div class="item">
            <p>{{ hint }}</p>
          </div>
        </div>
      </v-container>
    </div>
    <!-- search results -->
    <div :style="isLoading || noPatternSelected ? { visibility: 'hidden' } : {}">
      <v-container style="max-height: 90vh" class="overflow-y-auto">
        <v-row class="align-center justify-center pb-5">
          <h4>Search Results</h4>
        </v-row>
        <div class="meta-container">
          <v-row no-gutters class="mb-0">
            <p class="meta-info-font">Click on a bar chart to filter the search results.</p>
          </v-row>
          <v-row no-gutters class="mb-0">
            <v-col md="3"><p class="meta-info-font">Statistics:</p></v-col>
            <v-col md="4">
              <div style="height: 12vh">
                <div id="context-plot" style="height: inherit"></div>
              </div>
            </v-col>
            <v-col md="1"></v-col>
            <v-col md="4">
              <div style="height: 12vh">
                <div id="weekday-plot" style="height: inherit"></div>
              </div>
            </v-col>
          </v-row>
        </div>
        <div v-for="index in $props.showTop" :key="index">
          <div
            :style="rowHover === index ? { 'background-color': 'rgba(255, 0, 0, 0.3)' } : {}"
            @mouseover="hover(index)"
            @click="changeInputPattern(index)"
          >
            <v-row
              no-gutters
              :class="'mb-0 pattern-container pattern-container-' + index"
              :style="[
                (index === 1 || !selectedDay || currentWeekDay[index - 1] === selectedDay) &&
                (index === 1 ||
                  !timeInterval ||
                  (currentHour[index - 1] >= timeInterval[0] && currentHour[index - 1] < timeInterval[1]) ||
                  (timeInterval[0] === 21 &&
                    (currentHour[index - 1] >= timeInterval[0] || currentHour[index - 1] < timeInterval[1])))
                  ? {}
                  : { display: 'none', visibility: 'hidden' },
              ]"
            >
              <v-col md="1" class="pattern-info-index">
                <span v-if="index > 1" class="meta-info-font">{{ index }}</span>
                <span v-else class="meta-info-font input-label">Input</span>
              </v-col>
              <v-col md="7">
                <div style="height: 70px">
                  <div :id="'mylinechart' + index" style="height: inherit" />
                </div>
              </v-col>
              <v-col md="4" class="pattern-info-box">
                <p class="pattern-info-box-text">
                  Individual: <b>{{ currentPatientId[index - 1] }}</b><br />
                  Date: <b>{{ currentDate[index - 1] }} ({{ currentWeekDay[index - 1] }})</b><br />
                  Start of Pattern: <b>{{ currentDay[index - 1] }}</b>
                </p>
              </v-col>
            </v-row>
          </div>
        </div>
      </v-container>
    </div>
  </div>
</template>

<script>
import { mapStores } from 'pinia'
import Plotly from 'plotly.js-cartesian-dist-min'
import { range } from '../range'

import { usePixelChartStore } from '../stores/pixelChart'
import { useSimilarPatternsStore } from '../stores/similarPatterns'

export default {
  name: 'SimilarPatterns',
  props: {
    seqLen: { type: Number, required: true },
    windowSize: { type: Number, required: true },
    granularityLevel: { type: Number, required: true },
    norm: { type: String, required: true },
    allPatients: { type: Boolean, required: true },
    patientId: { type: Number, required: true },
    attribute: { type: String, required: true },
    showTop: { type: Number, required: true },
  },
  emits: ['showPattern'],
  data: () => ({
    isLoading: false,
    similarPatternsPatientId: null,
    noPatternSelected: true,
    // set when Vue removes this view, e.g. for a newer one: a late answer must not draw into the newer view
    unmounted: false,
    hint: 'Please select a Pattern.',
    lineChartData: [],
    // the values of every result's own sequence, which may reach into the next day or week
    sequences: [],
    patternStart: [],
    patternEnd: [],
    currentPatientId: [],
    currentTimeStamp: [],
    currentDate: [],
    currentDay: [],
    currentHour: [],
    currentWeekDay: [],
    weekdays: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
    selectedDay: null,
    timeInterval: null,

    // weekday chart data
    weekdayChart: {
      data: [
        {
          y: null,
          x: null,
          type: 'bar',
          marker: {
            color: [
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
            ],
          },
        },
      ],
      layout: {
        // the chart is narrow: weekdays by their initials, as in a calendar; shares as percentages
        xaxis: {
          tickangle: 0,
          tickvals: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
          ticktext: ['M', 'T', 'W', 'T', 'F', 'S', 'S'],
        },
        yaxis: { tickformat: '.0%' },
        margin: {
          l: 30,
          r: 30,
          b: 35,
          t: 10,
          pad: 0,
        },
      },

      config: {
        responsive: true,
        displayModeBar: false,
      },
    },
    contextChart: {
      data: [
        {
          y: null,
          x: null,
          type: 'bar',
          orientation: 'h',
          marker: {
            color: [
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
              'rgba(204,204,204,1)',
            ],
          },
        },
      ],
      layout: {
        yaxis: {
          autorange: 'reversed',
        },
        // shares from 0 to 100 %, upright, so that the labels fit below the narrow chart
        xaxis: { range: [0, 1], tickvals: [0, 0.5, 1], tickformat: '.0%', tickangle: 0 },
        margin: {
          l: 80,
          r: 20,
          b: 20,
          t: 10,
          pad: 0,
        },
      },
      config: {
        responsive: true,
        displayModeBar: false,
      },
    },
    rowHover: -1,
  }),
  computed: {
    ...mapStores(usePixelChartStore, useSimilarPatternsStore),
    selectedP() {
      return this.pixelChartStore.selectedPattern
    },
    yAxisRange() {
      // one range for all results, so they can be compared, scaled to the values shown
      const values = this.lineChartData.flat().filter((value) => Number.isFinite(value))
      const max = values.length ? Math.max(...values) : 1
      return [0, max * 1.1]
    },
  },
  watch: {
    selectedP(selectedPattern) {
      // when the selected Pattern changes
      this.loadData(selectedPattern)
    },
  },
  beforeUnmount() {
    this.unmounted = true
  },
  methods: {
    hover(i) {
      this.rowHover = i
    },
    changeInputPattern(index) {
      // get month
      // the date is YYYY-MM-DD; reading the month directly avoids time zone shifts
      const month = parseInt(this.currentDate[index - 1].split('-')[1])

      // the values of the sequence, rounded like those of the pixel chart; a gap stays a gap
      const selectedPattern = this.sequences[index - 1].map((value) => (value === null ? null : Math.round(value)))

      // show the person and month of this pattern in the pixel chart, and frame the pattern from where it starts
      this.$emit('showPattern', this.currentPatientId[index - 1], month, this.currentTimeStamp[index - 1])

      // search with this pattern as the new input
      this.pixelChartStore.changeSelectedStart({
        patientId: this.currentPatientId[index - 1],
        stamp: this.currentTimeStamp[index - 1],
      })
      this.pixelChartStore.changeSelectedPattern(selectedPattern)
    },

    async loadData(selectedPattern) {
      // a sequence with gaps, or one cut off at the end of the data, cannot be compared
      const complete =
        selectedPattern.length === this.$props.seqLen &&
        selectedPattern.every((value) => value !== null && value !== 'null')
      if (!complete) {
        this.noPatternSelected = true
        this.hint = 'This sequence has gaps or is cut off. Please select another one.'
        return
      }

      // set is loading to true
      this.isLoading = true

      // now a pattern is selected so set to false
      this.noPatternSelected = false

      // set similarPatternPatientId to global current Patient Id
      this.similarPatternsPatientId = this.$props.patientId

      // change to 0 if in global mode
      if (this.$props.allPatients) {
        this.similarPatternsPatientId = 0
      }

      // reset
      this.weekdayChart.data[0].marker.color = [
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
      ]
      // reset
      this.contextChart.data[0].marker.color = [
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
        'rgba(204,204,204,1)',
      ]

      this.selectedDay = null
      this.timeInterval = null
      this.lineChartData = []
      this.sequences = []
      this.patternStart = []
      this.patternEnd = []
      this.currentPatientId = []
      this.currentTimeStamp = []
      this.currentDate = []
      this.currentDay = []
      this.currentWeekDay = []
      this.currentHour = []

      // construct args object with parameters for api request
      const args = {}
      args['seqLen'] = this.$props.seqLen
      args['windowSize'] = this.$props.windowSize
      args['granularityLevel'] = this.$props.granularityLevel
      args['norm'] = this.$props.norm
      args['attribute'] = this.$props.attribute
      args['patientId'] = this.similarPatternsPatientId
      args['showTop'] = this.$props.showTop
      args['selectedPattern'] = selectedPattern
      // where the selected sequence starts: the backend lists it first, as the input
      const start = this.pixelChartStore.selectedStart
      args['start'] = start ? { patient_id: start.patientId, time_stamp: start.stamp } : undefined

      // call api and await response
      try {
        await this.similarPatternsStore.getSimilarPatterns(args)
        if (this.unmounted) {
          return
        }
      } catch (error) {
        console.error(error)
        this.isLoading = false
        this.noPatternSelected = true
        this.hint = `The search failed: ${error.message}`
        return
      }
      this.isLoading = false

      var tempMessage = this.similarPatternsStore.similarPatterns

      // push response to arrays
      for (let i = 0; i < tempMessage.length; i++) {
        this.lineChartData.push(tempMessage[i].complete_data)
        this.sequences.push(tempMessage[i].sequence)
        this.patternStart.push(tempMessage[i].pattern_start)
        this.patternEnd.push(tempMessage[i].pattern_end)
        this.currentPatientId.push(tempMessage[i].patient_id)
        this.currentTimeStamp.push(tempMessage[i].time_stamp)
        this.currentDate.push(tempMessage[i].time_stamp.split(' ')[0])
        this.currentDay.push(tempMessage[i].time_stamp.split(' ')[1])
        this.currentHour.push(parseInt(tempMessage[i].time_stamp.split(' ')[1].substring(0, 2)))
        // build the date in local time; new Date('YYYY-MM-DD') would be UTC and can shift the weekday
        const [year, monthOfYear, dayOfMonth] = tempMessage[i].time_stamp.split(' ')[0].split('-').map(Number)
        let day = this.weekdays[new Date(year, monthOfYear - 1, dayOfMonth).getDay()]
        this.currentWeekDay.push(day)
      }

      // get the meta data
      var contextData = this.similarPatternsStore.contextInfo
      var weekdayData = this.similarPatternsStore.weekdayInfo

      this.weekdayChart.data[0].x = Object.keys(weekdayData)
      this.weekdayChart.data[0].y = Object.values(weekdayData)

      this.contextChart.data[0].x = Object.values(contextData)
      this.contextChart.data[0].y = Object.keys(contextData)

      Plotly.newPlot('weekday-plot', this.weekdayChart.data, this.weekdayChart.layout, this.weekdayChart.config)

      // only show part of day if gran level is min or hours
      if (this.$props.granularityLevel < 4) {
        Plotly.newPlot('context-plot', this.contextChart.data, this.contextChart.layout, this.contextChart.config)
        this.onContextDataClick()
      }
      this.onWeekdayClick()

      this.createPlot()
    },
    onWeekdayClick() {
      var myPlot = document.getElementById('weekday-plot')
      var that = this

      myPlot.on('plotly_click', function (d) {
        // get index and x for clicked bar
        var j = 0
        var x
        for (var i = 0; i < d.points.length; i++) {
          j = d.points[i].pointIndex
          x = d.points[i].x
        }

        // reset color of all bars
        that.weekdayChart.data[0].marker.color = [
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
        ]

        // change color for specific bar to red
        that.weekdayChart.data[0].marker.color.splice(j, 1, 'rgba(222,45,38,0.8)')

        // reload plot with new color
        Plotly.newPlot('weekday-plot', that.weekdayChart.data, that.weekdayChart.layout, that.weekdayChart.config)

        // change selected day to x
        that.selectedDay = x

        // call function again to make it clickable again
        that.onWeekdayClick()
      })

      myPlot.on('plotly_doubleclick', function () {
        // reset color on doubleclick
        that.weekdayChart.data[0].marker.color = [
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
        ]
        Plotly.newPlot('weekday-plot', that.weekdayChart.data, that.weekdayChart.layout, that.weekdayChart.config)
        that.selectedDay = null
        that.onWeekdayClick()
      })
    },

    onContextDataClick() {
      var myPlot = document.getElementById('context-plot')
      var that = this

      myPlot.on('plotly_click', function (d) {
        // get index and x for clicked bar
        var j = 0
        var y
        for (var i = 0; i < d.points.length; i++) {
          j = d.points[i].pointIndex
          y = d.points[i].y
        }

        // reset color of all bars
        that.contextChart.data[0].marker.color = [
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
        ]

        // change color for specific bar to red
        that.contextChart.data[0].marker.color.splice(j, 1, 'rgba(222,45,38,0.8)')

        // reload plot with new color
        Plotly.newPlot('context-plot', that.contextChart.data, that.contextChart.layout, that.contextChart.config)

        // change time interval dep on which part of day is clicked
        if (y === 'morning') {
          that.timeInterval = [3, 9]
        }
        if (y === 'afternoon') {
          that.timeInterval = [9, 15]
        }
        if (y === 'evening') {
          that.timeInterval = [15, 21]
        }
        if (y === 'night') {
          that.timeInterval = [21, 3]
        }

        // call function again to make it clickable again
        that.onContextDataClick()
      })

      myPlot.on('plotly_doubleclick', function () {
        // reset color on doubleclick
        that.contextChart.data[0].marker.color = [
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
          'rgba(204,204,204,1)',
        ]
        Plotly.newPlot('context-plot', that.contextChart.data, that.contextChart.layout, that.contextChart.config)
        that.timeInterval = null
        that.onContextDataClick()
      })
    },

    createPlot() {
      for (let i = 0; i < this.lineChartData.length; i++) {
        this.drawPlot(i)
      }
    },

    drawPlot(i) {
      var trace1 = {
        x: range(0, this.lineChartData[i].length),
        y: this.lineChartData[i],
        type: 'scatter',
      }

      var data = [trace1]

      var layout = {
        xaxis: {},
        yaxis: {
          range: this.yAxisRange,
          zeroline: false,
        },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',

        margin: {
          l: 25,
          r: 10,
          b: 0,
          t: 2,
          pad: 0,
        },
        shapes: [
          {
            // black border
            type: 'rect',
            xref: 'x',
            yref: 'paper',
            x0: this.patternStart[i],
            y0: 0,
            x1: this.patternEnd[i],
            y1: 1,
            line: {
              color: 'rgba(0,0,0,1)',
            },
          },
          {
            // red rectangle
            type: 'rect',
            xref: 'x',
            yref: 'paper',
            x0: this.patternStart[i],
            y0: 0,
            x1: this.patternEnd[i],
            y1: 1,
            fillcolor: '#ea0c0c',
            opacity: 0.2,
            line: {
              color: 'rgba(0,0,0,1)',
            },
          },
        ],
      }

      if (i === 0) {
        layout.xaxis.showticklabels = true
        layout.margin.b = 13
      }

      var config = {
        responsive: true,
        displayModeBar: false,
      }

      var plotPosition = i + 1

      Plotly.newPlot('mylinechart' + plotPosition, data, layout, config)
    },
  },
}
</script>

<style scoped>
/* in Vuetify's override layer, so its utility classes (pa-0, mt-3, ...) still win, as in Vuetify 2 */
@layer vuetify-overrides {
  .pattern-container {
    border-bottom: solid;
    border-right: solid;
    border-left: solid;
    cursor: pointer;
  }

  .pattern-info-box {
    border-left: solid;
  }

  .pattern-info-box-text {
    font-family: 'Open Sans', verdana, arial, sans-serif;
    font-size: 13px;
    margin-left: 3px;
  }

  .pattern-container-1 {
    background-color: #c5c5c5;
  }

  .pattern-info-index {
    border-right: solid;
  }

  .meta-container {
    border-top: solid;
    border-bottom: solid;
    border-right: solid;
    border-left: solid;
  }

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

  .similar-pattern-container {
    margin-right: 9px;
  }

  .no-pattern-selected-container {
    width: 100%;
    display: flex;
    height: 85vh;
    justify-content: center;
  }
  .item {
    font-weight: bold;
    align-self: center;
  }
  .meta-info-font {
    font-family: 'Open Sans', verdana, arial, sans-serif;
    font-size: 14px;
    margin-bottom: 5px;
    margin-top: 5px;
    margin-left: 5px;
  }

  /* fits the narrow index column */
  .input-label {
    font-size: 12px;
    margin-left: 2px;
  }
}
</style>
