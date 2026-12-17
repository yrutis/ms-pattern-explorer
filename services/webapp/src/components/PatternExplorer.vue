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
      <v-container>
        <v-row class="justify-center">
          <v-col md="6" class="d-flex justify-center pt-0">
            <h4 v-if="patternExplorerPatientId === 0">Global Pattern Explorer</h4>
            <h4 v-else>Pattern Explorer for Indiv. {{ patternExplorerPatientId }}</h4>
            <v-dialog v-model="dialog" width="80vw">
              <template #activator="{ props }">
                <v-icon size="large" color="indigo" v-bind="props" class="ml-2 align-self-start">
                  mdi-information-outline
                </v-icon>
              </template>
              <v-card>
                <v-card-title>How to read the Pattern Explorer</v-card-title>
                <v-card-text>
                  <v-row>
                    <v-col md="5">
                      <img src="@/assets/help/grid.png" alt="All cells of the Pattern Explorer" width="100%" />
                    </v-col>
                    <v-col md="7" class="help-text">
                      <p>
                        The Pattern Explorer groups all sequences of the chosen length with a self-organizing map (SOM).
                        Each cell holds one group. Neighboring cells hold similar sequences; cells far apart differ
                        most.
                      </p>
                      <div class="help-cell">
                        <img src="@/assets/help/cell.png" alt="One cell of the Pattern Explorer" />
                        <ul>
                          <li><b># n</b>: number of sequences in the cell</li>
                          <li><b>red line</b>: mean of the sequences</li>
                          <li><b>red band</b>: middle half of the sequences, from the 25th to the 75th percentile</li>
                          <li><b>gray lines</b>: minimum and maximum</li>
                          <li>
                            <b>bars</b>: when the sequences occur, by part of day, weekday or person, as chosen under
                            <i>Select Info</i>
                          </li>
                        </ul>
                      </div>
                      <p>
                        The lines show normalized values (MinMax or Z-Score, as chosen on the left), so cells compare
                        shapes rather than absolute levels. Click a cell to mark its sequences in the overview.
                      </p>
                    </v-col>
                  </v-row>
                </v-card-text>
                <v-card-actions>
                  <v-spacer></v-spacer>

                  <v-btn color="indigo" variant="text" @click="dialog = false"> Got it! </v-btn>
                </v-card-actions>
              </v-card>
            </v-dialog>
          </v-col>
          <v-col md="2" class="pt-1 px-1" style="margin-top: -12px; padding-bottom: 7px">
            <!-- more than four entries (the weekdays) in two columns, so the legend keeps the height of four rows -->
            <div v-if="legend" class="stat-legend" :class="{ 'stat-legend--columns': legend.length > 4 }">
              <div v-for="item in legend" :key="item.label" class="stat-legend-item" :title="item.title">
                <span class="stat-legend-swatch" :style="{ background: item.color }"></span>{{ item.label }}
              </div>
            </div>
          </v-col>
          <v-col md="4" class="pt-1 pb-0">
            <v-select
              v-model="currentStatValue"
              :items="statList"
              label="Select Info"
              color="indigo"
              density="compact"
              @update:model-value="changeStat"
            ></v-select>
          </v-col>
        </v-row>
        <v-container style="max-height: 88vh" class="overflow-y-auto pr-0 pl-0 pt-0">
          <v-row v-for="n in $props.somSize" :key="n" :class="'mb-' + Math.floor(12 / $props.somSize)" no-gutters>
            <v-col v-for="k in somSize" :key="k">
              <div style="border: 1px solid black; margin-right: 3px; margin-bottom: 3px">
                <div style="height: 7.5vh">
                  <div :id="'plot' + n + '_' + k" :row="n" :col="k" style="height: inherit" @click="clickedPattern" />
                </div>
                <div style="height: 4vh; border-top: 1px solid rgba(0, 0, 0, 0.3)">
                  <div :id="'bar' + n + '_' + k" :row="n" :col="k" style="height: inherit" />
                </div>
              </div>
            </v-col>
          </v-row>
        </v-container>
      </v-container>
    </div>
  </div>
</template>

<script>
import { mapStores } from 'pinia'
import { markRaw } from 'vue'
import Plotly from 'plotly.js-cartesian-dist-min'

import { parseField, request } from '../api'
import { cellOf } from '../sequenceStarts'
import { usePixelChartStore } from '../stores/pixelChart'

import { range } from '../range'

// colors of the small bar charts in each cell, shared with the legend
const PART_OF_DAY = [
  { label: 'morning', color: '#E8EAF6', title: '03:00 to 09:00' },
  { label: 'afternoon', color: '#C5CAE9', title: '09:00 to 15:00' },
  { label: 'evening', color: '#9FA8DA', title: '15:00 to 21:00' },
  { label: 'night', color: '#7986CB', title: '21:00 to 03:00' },
]
const WEEKDAYS = [
  { label: 'Mon', color: 'yellow' },
  { label: 'Tue', color: 'pink' },
  { label: 'Wed', color: 'green' },
  { label: 'Thu', color: 'orange' },
  { label: 'Fri', color: 'lightblue' },
  { label: 'Sat', color: 'purple' },
  { label: 'Sun', color: 'red' },
]

export default {
  name: 'PatternExplorer',
  props: {
    patientId: { type: Number, required: true },
    attribute: { type: String, required: true },
    granularityLevel: { type: Number, required: true },
    seqLen: { type: Number, required: true },
    windowSize: { type: Number, required: true },
    norm: { type: String, required: true },
    trainingIter: { type: Number, required: true },
    somSize: { type: Number, required: true },
    allPatients: { type: Boolean, required: true },
  },
  emits: ['changeSelectedCell', 'changeCurrentPatient'],
  data: () => ({
    isLoading: true,
    // why the map could not be computed
    error: null,
    patternExplorerPatientId: null,
    data: [],
    // where the sequences of every cell start, per person
    sequenceStarts: null,
    // cancels the request when Vue removes this view, e.g. for a newer one after submit
    cancel: null,
    currentlySelectedPattern: null,
    currentlySelectedRow: null,
    currentlySelectedCol: null,
    patientDist: null,
    currentStatValue: null,
    dialog: false,

    layout: {
      margin: {
        l: 0,
        r: 0,
        b: 0,
        t: 0,
        pad: 0,
      },
    },
    config: {
      responsive: true,
      displayModeBar: false,
    },
  }),

  computed: {
    legend() {
      if (this.currentStatValue === 'Part of Day Info') {
        return PART_OF_DAY
      }
      if (this.currentStatValue === 'Weekday Info') {
        return WEEKDAYS
      }
      return null
    },
    statList() {
      // dropdown list of available stats depends on granularity level and if all patients are selected

      if (this.$props.granularityLevel !== 4 && !this.$props.allPatients) {
        return ['Part of Day Info']
      }
      if (this.$props.granularityLevel !== 4 && this.$props.allPatients) {
        return ['Part of Day Info', 'Individual Distribution']
      }
      if (this.$props.granularityLevel === 4 && this.$props.allPatients) {
        return ['Weekday Info', 'Individual Distribution']
      } else {
        return ['Weekday Info']
      }
    },
    currentStat: {
      get() {
        if (this.$props.granularityLevel !== 4) {
          return 'Part of Day Info'
        } else {
          return 'Weekday Info'
        }
      },
    },

    xAxis() {
      return range(0, this.$props.seqLen)
    },
    yRange() {
      // create y range depending if minmax or zscore is selected
      if (this.$props.norm === 'MinMax') {
        // end the axis at 1.1 instead of 1 so the top gridline stays visible and cells can be compared
        return [0, 1.1]
      } else {
        // for z score normalization use -3, 3 because most of the points lie in this range
        return [-3, 3]
      }
    },
    ...mapStores(usePixelChartStore),
    selectedStart() {
      // where the sequence selected in the pixel chart starts
      return this.pixelChartStore.selectedStart
    },
  },
  watch: {
    selectedStart(start) {
      // in any case, remove previous selected som cell
      this.unSelectPattern()
      if (!start || !this.sequenceStarts) {
        return
      }

      // the cell that holds the selected sequence, if it is one of the sequences of this map
      const cell = cellOf(this.sequenceStarts, String(start.patientId), start.stamp)
      if (cell) {
        const [[row, col]] = this.parseTuple(cell)
        this.selectCell(row + 1, col + 1)
      }
    },
  },

  beforeUnmount() {
    this.cancel?.abort()
  },

  created() {
    this.currentStatValue = this.currentStat
    this.fetchData()
  },
  methods: {
    changeStat(event) {
      // change the statistics and show selected statistics
      this.currentStatValue = event

      for (var i = 0; i < this.data.length; i++) {
        this.createMetaChart(i)
      }
    },

    parseTuple(t) {
      // helper function to parse tuples
      return JSON.parse('[' + t.replace(/\(/g, '[').replace(/\)/g, ']') + ']')
    },

    fetchData() {
      // construct request url to retrieve data
      this.patternExplorerPatientId = this.$props.patientId
      if (this.$props.allPatients) {
        this.patternExplorerPatientId = 0
      }

      const path =
        '/patternexplorer/' +
        this.patternExplorerPatientId +
        '?attribute=' +
        this.$props.attribute +
        '&granularityLevel=' +
        this.$props.granularityLevel +
        '&seqLen=' +
        this.$props.seqLen +
        '&windowSize=' +
        this.$props.windowSize +
        '&norm=' +
        this.$props.norm +
        '&somShape=' +
        this.$props.somSize +
        '&trainingIter=' +
        this.$props.trainingIter

      // train the SOM and draw the cells
      this.cancel = new AbortController()
      request(path, { signal: this.cancel.signal })
        .then((data) => {
          this.data = parseField(data.message)
          // only read, and up to some megabytes: no need for Vue to watch every number
          this.sequenceStarts = markRaw(data.sequence_starts)
          this.pixelChartStore.changeSequenceStarts(this.sequenceStarts)
          this.contextInfo = parseField(data.context_info)
          this.patientDist = parseField(data.patients_seq_ratio_list)
          for (var i = 0; i < this.data.length; i++) {
            this.createLineChart(i)
            this.createMetaChart(i)
          }
          this.isLoading = false
        })
        .catch((error) => {
          // a request cancelled for a newer one is no error
          if (error.name !== 'AbortError') {
            console.error(error)
            this.error = error.message
          }
        })
    },
    createMetaChart(i) {
      // method responsible to create the plot for the meta chart

      if (this.currentStatValue === 'Part of Day Info') {
        this.createPartOfDayPlot(i)
      } else if (this.currentStatValue === 'Weekday Info') {
        this.createWeekDayPlot(i)
      } else if (this.currentStatValue === 'Individual Distribution') {
        // default color white (none is selected at start)
        var color = ['rgba(204,204,204,1)', 'rgba(204,204,204,1)', 'rgba(204,204,204,1)']
        this.createPatientDistPlot(i, color)
      }
    },

    createPartOfDayPlot(i) {
      var barPlotLocation = this.parseTuple(this.contextInfo[i]['position'])
      var row = barPlotLocation[0] + 1
      var col = barPlotLocation[1] + 1
      var data = [
        {
          x: PART_OF_DAY.map((part) => part.label),
          y: [
            this.contextInfo[i]['morning'],
            this.contextInfo[i]['afternoon'],
            this.contextInfo[i]['evening'],
            this.contextInfo[i]['night'],
          ],
          type: 'bar',
          marker: {
            color: PART_OF_DAY.map((part) => part.color),
          },
          hoverinfo: 'y',
        },
      ]
      var layout = this.layout
      layout.yaxis = { range: [0, 1] }
      layout.margin.b = 0
      layout.margin.t = 0
      layout.margin.r = 0
      layout.margin.l = 0
      Plotly.newPlot('bar' + row + '_' + col, data, layout, this.config)
    },

    createWeekDayPlot(i) {
      var barPlotLocation = this.parseTuple(this.contextInfo[i]['position'])
      var row = barPlotLocation[0] + 1
      var col = barPlotLocation[1] + 1
      var data = [
        {
          x: WEEKDAYS.map((day) => day.label),
          y: [
            this.contextInfo[i]['Mon'],
            this.contextInfo[i]['Tue'],
            this.contextInfo[i]['Wed'],
            this.contextInfo[i]['Thu'],
            this.contextInfo[i]['Fri'],
            this.contextInfo[i]['Sat'],
            this.contextInfo[i]['Sun'],
          ],
          type: 'bar',
          marker: {
            color: WEEKDAYS.map((day) => day.color),
          },
        },
      ]
      this.layout.margin.b = 0
      this.layout.yaxis = { range: [0, 1] }
      Plotly.newPlot('bar' + row + '_' + col, data, this.layout, this.config)
    },

    createPatientDistPlot(i, color) {
      var barPlotLocation = this.parseTuple(this.patientDist[i]['position'])
      var row = barPlotLocation[0][0] + 1
      var col = barPlotLocation[0][1] + 1
      // up to three people; a cell can hold sequences of fewer
      var top = ['patient_1', 'patient_2', 'patient_3'].map((key) => this.patientDist[i][key]).filter(Boolean)
      var data = [
        {
          x: top.map((patient) => '' + patient.id),
          y: top.map((patient) => patient.seq_dist),
          type: 'bar',
          hoverinfo: 'y',
          marker: {
            color: color,
          },
        },
      ]
      this.layout.margin.b = 20

      Plotly.newPlot('bar' + row + '_' + col, data, this.layout, this.config)

      // create click event
      this.onPatientClick(row, col, data, this.layout, this.config)
    },

    onPatientClick(row, col, data, layout, config) {
      var myPlot = document.getElementById('bar' + row + '_' + col)
      var that = this
      var color

      myPlot.on('plotly_click', function (d) {
        var j = 0
        var x
        for (var i = 0; i < d.points.length; i++) {
          j = d.points[i].pointIndex
          x = d.points[i].x

          // get patient Id as Int
          x = parseInt(x)
        }

        // change color to red because selected
        data[0].marker.color.splice(j, 1, 'rgba(222,45,38,0.8)')

        // search for this patient in other meta plots and change corresponding color to red
        Plotly.newPlot('bar' + row + '_' + col, data, layout, config)
        for (i = 0; i < that.patientDist.length; i++) {
          if (x === that.patientDist[i]['patient_1']?.id) {
            color = ['rgba(222,45,38,0.8)', 'rgba(204,204,204,1)', 'rgba(204,204,204,1)']
            that.createPatientDistPlot(i, color)
          } else if (x === that.patientDist[i]['patient_2']?.id) {
            color = ['rgba(204,204,204,1)', 'rgba(222,45,38,0.8)', 'rgba(204,204,204,1)']
            that.createPatientDistPlot(i, color)
          } else if (x === that.patientDist[i]['patient_3']?.id) {
            color = ['rgba(204,204,204,1)', 'rgba(204,204,204,1)', 'rgba(222,45,38,0.8)']
            that.createPatientDistPlot(i, color)
          } else {
            color = ['rgba(204,204,204,1)', 'rgba(204,204,204,1)', 'rgba(204,204,204,1)']
            that.createPatientDistPlot(i, color)
          }
        }

        // emit event to change current patient in the control panel component and update pixelchart
        // show this person in the pixel chart, with the sequences of this cell framed
        that.$emit('changeCurrentPatient', x, that.selectCell(row, col))

        // call click function again (needed for plotly)
        that.onPatientClick(row, col, data, layout, config)
      })
    },

    selectCell(row, col) {
      // mark the cell in row and col (counted from 1) as the selected one; returns its key, e.g. "(0, 2)"
      this.unSelectPattern()
      const plotElement = document.getElementById('plot' + row + '_' + col)
      plotElement.childNodes[0].childNodes[0].childNodes[2].style.backgroundColor = 'rgba(255, 0, 0, 0.3)'
      this.currentlySelectedPattern = plotElement
      this.currentlySelectedRow = row
      this.currentlySelectedCol = col
      return '(' + (row - 1) + ', ' + (col - 1) + ')'
    },

    clickedPattern(event) {
      // frame the sequences of this cell in the pixel chart; a cell without sequences has no chart to select
      const target = event.currentTarget
      if (!target.querySelector('.main-svg')) {
        return
      }
      this.$emit(
        'changeSelectedCell',
        this.selectCell(Number(target.attributes.row.value), Number(target.attributes.col.value)),
      )
    },

    unSelectPattern() {
      if (this.currentlySelectedPattern) {
        this.currentlySelectedPattern.childNodes[0].childNodes[0].childNodes[2].style.backgroundColor = ''
      }
    },

    createLineChart(id) {
      // minimum (gray line)
      var trace1 = {
        x: this.xAxis,
        y: this.data[id][1],
        fill: 'none',
        type: 'scatter',
        line: {
          color: 'grey',
        },
        mode: 'lines',
      }

      // 25th quantile
      var trace2 = {
        x: this.xAxis,
        y: this.data[id][5],
        fill: 'none',
        type: 'scatter',
        line: {
          color: '#ff5349',
        },
        mode: 'lines',
      }

      // avg
      var trace3 = {
        x: this.xAxis,
        y: this.data[id][2],
        fill: 'tonexty',
        fillcolor: '#ff5349',
        type: 'scatter',
        line: {
          color: 'red',
        },
        mode: 'lines',
      }

      // 75 quantile
      var trace4 = {
        x: this.xAxis,
        y: this.data[id][6],
        fill: 'tonexty',
        fillcolor: '#ff5349',
        type: 'scatter',
        line: {
          color: '#ff5349',
        },
        mode: 'lines',
      }

      // max
      var trace5 = {
        x: this.xAxis,
        y: this.data[id][3],
        fill: 'none',
        type: 'scatter',
        line: {
          color: 'grey',
        },
        mode: 'lines',
      }

      const row = this.data[id][0][0] + 1
      const col = this.data[id][0][1] + 1
      const element = document.getElementById('plot' + row + '_' + col)

      // the number of sequences; large numbers in small cells get smaller type, so they fit
      const title = '# ' + this.data[id][4]
      const titleSize = Math.min(13, Math.floor(element.clientWidth / (0.62 * title.length + 1)))

      var data = [trace1, trace2, trace3, trace4, trace5]
      var layout = {
        hovermode: false,
        showlegend: false,
        title: {
          text: title,
          font: {
            size: titleSize,
          },
        },
        xaxis: {
          zeroline: false,
          showline: true,
          showgrid: true,
        },
        yaxis: {
          zeroline: true,
          showline: true,
          range: this.yRange,
        },
        margin: {
          l: 0,
          r: 0,
          b: 0,
          t: 20,
          pad: 10,
        },
      }
      var config = {
        responsive: true,
        displayModeBar: false,
      }

      Plotly.newPlot(element, data, layout, config)
    },
  },
}
</script>

<style scoped>
/* in Vuetify's override layer, so its utility classes (pa-0, mt-3, ...) still win, as in Vuetify 2 */
@layer vuetify-overrides {
  .help-text {
    font-size: 14px;
  }

  .help-text p {
    margin-bottom: 12px;
  }

  .help-text ul {
    padding-left: 20px;
  }

  .help-cell {
    display: flex;
    align-items: flex-start;
    gap: 16px;
    margin-bottom: 12px;
  }

  .help-cell img {
    width: 110px;
    flex: none;
    border: 1px solid rgba(0, 0, 0, 0.2);
  }

  .stat-legend {
    font-size: 10px;
    line-height: 13px;
    white-space: nowrap;
    color: rgba(0, 0, 0, 0.7);
  }

  .stat-legend--columns {
    display: grid;
    grid-template-columns: repeat(2, auto);
    justify-content: start;
    column-gap: 6px;
  }

  .stat-legend-swatch {
    display: inline-block;
    width: 9px;
    height: 9px;
    margin-right: 3px;
    border: 1px solid rgba(0, 0, 0, 0.2);
    vertical-align: -1px;
  }

  .loading-spinner-container {
    width: 100%;
    height: 90vh;

    position: relative;
  }

  .loading-spinner-location {
    height: 100px;
    width: 100px;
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
}
</style>
