<template>
  <v-container fluid class="main-content-wrapper">
    <v-row>
      <v-col cols="12" md="2" xl="2" class="sideBar pa-0">
        <div id="left-pane">
          <v-row>
            <v-col cols="12" sm="12">
              <div class="control-panel-font">Data</div>
            </v-col>
          </v-row>
          <!-- DATA -->

          <v-row>
            <v-col cols="12" sm="6">
              <v-select
                v-model="currentPatient"
                :items="patientList"
                label="Select an individual"
                density="compact"
                @update:model-value="changeCurrentPatient"
              ></v-select>
            </v-col>
            <v-col cols="12" sm="6">
              <v-select
                v-model="currentAttribute"
                :items="attributes"
                label="Select an attribute"
                density="compact"
              ></v-select>
            </v-col>
          </v-row>
          <!-- patient and attribute selection -->
          <v-row class="mt-0">
            <v-col cols="12" sm="12">
              <div class="control-panel-font">Data Processing</div>
            </v-col>
          </v-row>
          <!-- Data Processing -->
          <v-row>
            <v-col cols="12" sm="12" class="pt-0">
              <v-slider
                v-model="timeGranularity.val"
                class="align-center granularity-slider"
                label="Time Granularity"
                :max="timeGranularity.max"
                :min="timeGranularity.min"
                hide-details
                :step="1"
                :ticks="granularityTicks"
                show-ticks="always"
                tick-size="4"
              />
            </v-col>
          </v-row>
          <!-- granularity -->
          <v-row>
            <v-col cols="12" sm="12" class="pb-0">
              <v-slider
                v-model="seqLen.val"
                class="align-center mt-3"
                label="Sequence Length"
                :max="seqLen.max"
                :min="seqLen.min"
                :step="1"
                :thumb-size="20"
                thumb-label="always"
              />
            </v-col>
          </v-row>
          <!-- seqlen -->

          <v-row class="mt-0">
            <v-col cols="12" sm="12">
              <div class="control-panel-font">Pixel Chart</div>
            </v-col>
          </v-row>
          <!-- PIXEL CHART -->

          <v-row v-if="applied.timeGranularity !== 4">
            <v-col cols="12" sm="6" class="pb-0">
              <v-select
                v-model="month"
                :items="months"
                label="Select a month"
                density="compact"
                @update:model-value="changeMonth"
              ></v-select>
            </v-col>
          </v-row>
          <!-- month -->
          <v-row class="mt-0 pt-0">
            <v-col cols="12" sm="12" class="mt-0 pt-0 pb-0">
              <v-checkbox v-model="colorScale" label="Colorscale over all Individuals"></v-checkbox>
            </v-col>
          </v-row>
          <!-- colorscale -->
          <div id="bottom-left-pane">
            <v-row>
              <!-- tabs -->

              <v-tabs v-model="tab" bg-color="transparent">
                <v-tab :value="0">PatExp</v-tab>
                <v-tab :value="1">SimPat</v-tab>
              </v-tabs>
            </v-row>

            <v-tabs-window v-model="tab" class="settings-window">
              <v-tabs-window-item :value="0">
                <!-- Pattern Explorer Tab content-->

                <v-row>
                  <v-col cols="12" sm="12">
                    <div class="control-panel-font">Pattern Explorer Settings</div>
                  </v-col>
                </v-row>
                <v-row>
                  <v-col cols="12" sm="6" class="pb-0">
                    <v-select
                      v-model="currentNormStrategy"
                      :items="normStrategies"
                      label="Select a normalization"
                      density="compact"
                    ></v-select>
                  </v-col>
                  <v-col cols="12" sm="6" class="pb-0">
                    <v-select
                      v-model="somSize"
                      :items="patternSize"
                      label="Select the SOM shape"
                      density="compact"
                    ></v-select>
                  </v-col>
                </v-row>
                <!-- norm strategy -->

                <v-row>
                  <v-col cols="12" sm="12" class="pt-0 pb-0">
                    <v-checkbox v-model="allPatients" label="Global Pattern Explorer"></v-checkbox>
                  </v-col>
                </v-row>

                <v-row>
                  <v-col cols="12" sm="12" class="pb-0 pt-0">
                    <v-slider
                      v-model="trainingIter.val"
                      class="align-center mt-5"
                      label="Training Iterations"
                      :max="trainingIter.max"
                      :min="trainingIter.min"
                      :step="1"
                      :thumb-size="28"
                      thumb-label="always"
                    >
                      <template #thumb-label="{ modelValue }">{{ formatIterations(modelValue) }}</template>
                    </v-slider>
                  </v-col>
                </v-row>
              </v-tabs-window-item>
              <v-tabs-window-item :value="1">
                <!-- Similarity Pattern Tab content-->

                <v-row>
                  <v-col cols="12" sm="12">
                    <div class="control-panel-font">Similarity Pattern Settings</div>
                  </v-col>
                </v-row>
                <v-row>
                  <v-col cols="12" sm="12">
                    <v-checkbox v-model="allPatients" label="Include all individuals"></v-checkbox>
                  </v-col>
                </v-row>
                <v-row>
                  <v-col cols="12" sm="12">
                    <v-slider
                      v-model="showTop.val"
                      class="align-center"
                      label="Amount to show"
                      :max="showTop.max"
                      :min="showTop.min"
                      :step="1"
                      :thumb-size="20"
                      thumb-label="always"
                    />
                  </v-col>
                </v-row>
              </v-tabs-window-item>
            </v-tabs-window>

            <v-row class="submit-row">
              <v-col cols="12" sm="6" class="text-center"></v-col>
              <v-col cols="12" sm="6" class="text-center">
                <v-btn class="mr-4" @click="submitChanges"> submit </v-btn>
              </v-col>
            </v-row>
          </div>
        </div>
      </v-col>

      <v-col cols="12" md="4" xl="4" class="pl-0 pr-0">
        <v-alert v-if="error" type="error" variant="tonal" class="ma-4">{{ error }}</v-alert>
        <pixel-chart
          v-if="month !== null"
          :key="pixelChartId"
          :month="month"
          :patient-id="currentPatient"
          :seq-len="applied.seqLen"
          :window-size="applied.windowSize"
          :granularity-level="applied.timeGranularity"
          :selection="selection"
          :attribute="applied.currentAttribute"
          :norm="applied.currentNormStrategy"
          :auto-color-scale="applied.colorScale"
        />
      </v-col>

      <v-col cols="12" md="4" xl="4" class="pl-0 pr-0">
        <PatternExplorer
          v-if="showPatternExplorer"
          :key="patternExplorerId"
          :patient-id="currentPatient"
          :all-patients="applied.allPatients"
          :attribute="applied.currentAttribute"
          :granularity-level="applied.timeGranularity"
          :seq-len="applied.seqLen"
          :window-size="applied.windowSize"
          :norm="applied.currentNormStrategy"
          :training-iter="applied.trainingIter"
          :som-size="applied.currentPatternSize"
          @change-selected-cell="changeSelectedCell"
          @change-current-patient="changeCurrentPatient"
        />
        <similar-patterns
          v-else
          :key="similarPatternsId"
          :granularity-level="applied.timeGranularity"
          :all-patients="applied.allPatients"
          :patient-id="currentPatient"
          :seq-len="applied.seqLen"
          :window-size="applied.windowSize"
          :norm="applied.currentNormStrategy"
          :attribute="applied.currentAttribute"
          :show-top="applied.showTop"
          @show-pattern="showPattern"
        />
      </v-col>
      <v-col md="2" xl="2" class="pl-0 pr-2">
        <v-row class="align-center justify-center mx-0 pb-2 pt-3">
          <h4>History</h4>
        </v-row>
        <v-row class="mx-0 pb-2">
          <v-divider></v-divider>
        </v-row>

        <v-row class="mx-0">
          <v-expansion-panels>
            <v-expansion-panel v-for="(item, i) in historyObject" :key="i">
              <v-expansion-panel-title>
                Configuration {{ i + 1 }} (Individual: {{ item.currentPatient }})
              </v-expansion-panel-title>
              <v-expansion-panel-text>
                <p>
                  <b>Data</b><br />
                  Individual: {{ item.currentPatient }}<br />
                  Attribute: {{ item.currentAttribute }}<br /><br />
                  <b>Data Processing</b><br />
                  Time Granularity: {{ timeGranularity.ticksLabels[item.timeGranularity - 1] }}<br />
                  Sequence Length: {{ item.seqLen }}<br /><br />
                  <b>Pixel Chart</b><br />
                  Month: {{ item.month }}<br />
                  Colorscale over all Individuals: {{ item.colorScale }}<br /><br />
                  <b>Pattern Explorer</b><br />
                  Normalization Strategy: {{ item.currentNormStrategy }}<br />
                  Global Pattern Explorer: {{ item.allPatients }}<br />
                  SOM Shape: {{ item.currentPatternSize }}<br />
                  Training Iterations: {{ item.trainingIter * 100 }}<br /><br />
                  <b>Similar Pattern</b><br />
                  Include all Individuals: {{ item.allPatients }}<br />
                  Amount to show: {{ item.showTop }}<br />
                </p>

                <v-card-actions>
                  <v-spacer></v-spacer>

                  <v-btn variant="text" color="primary" @click="revertHistory(i)"> Restore </v-btn>
                </v-card-actions>
              </v-expansion-panel-text>
            </v-expansion-panel>
          </v-expansion-panels>
        </v-row>
      </v-col>
    </v-row>
  </v-container>
</template>

<script>
import PatternExplorer from './PatternExplorer.vue'
import PixelChart from './PixelChart.vue'
import SimilarPatterns from './SimilarPatterns.vue'
import { request } from '../api'

export default {
  name: 'ControlPanel',
  components: { PatternExplorer, PixelChart, SimilarPatterns },
  data: () => ({
    tab: 0,
    allPatients: false,
    showPatternExplorer: true,
    colorScale: false,
    patients: [],
    // months with data of the current person, and the one shown; null until they are loaded
    months: [],
    patternSize: [3, 4, 5, 6, 7, 8, 9],
    month: null,
    currentAttribute: 'heartrate',
    attributes: ['heartrate', 'steps'],
    pixelChartId: 0,
    patternExplorerId: 0,
    similarPatternsId: 0,
    somSize: 7,
    currentPatient: 1,
    normStrategies: ['MinMax', 'Z-Score'],
    currentNormStrategy: 'MinMax',
    timeGranularity: {
      min: 1,
      val: 3,
      max: 4,
      ticksLabels: ['1 min', '15 min', '1 hour', '1 day'],
    },
    seqLen: {
      min: 2,
      val: 6,
      max: 24,
    },
    // the step between the starts of two sequences; the app has no control for it and uses every time step,
    // while the API accepts 1 to 10
    windowSize: {
      min: 1,
      val: 1,
      max: 10,
    },
    trainingIter: {
      min: 1,
      val: 50,
      max: 100,
    },
    showTop: {
      min: 5,
      val: 10,
      max: 20,
    },
    // the settings of the last submit, which the charts show; the controls may already differ
    applied: null,
    // what the pixel chart frames: { cell } of the Pattern Explorer, or { patientId, starts } of a similar pattern
    selection: null,
    historyObject: [],
    // why the people or their months could not be loaded
    error: null,
  }),
  computed: {
    patientList() {
      return this.patients
    },
    granularityTicks() {
      // slider value -> label, e.g. { 1: '1 min', 2: '15 min', ... }
      return Object.fromEntries(this.timeGranularity.ticksLabels.map((label, i) => [i + 1, label]))
    },
  },

  created() {
    this.applied = this.draftSettings()
  },

  async mounted() {
    try {
      await this.loadPatients()
    } catch (error) {
      console.error(error)
      this.error = error.message
      return
    }
    if (await this.loadMonths()) {
      this.updateHistory()
    }
  },

  methods: {
    draftSettings() {
      // the settings in the controls; with submit they become the applied ones
      return {
        currentAttribute: this.currentAttribute,
        timeGranularity: this.timeGranularity.val,
        seqLen: this.seqLen.val,
        colorScale: this.colorScale,
        currentNormStrategy: this.currentNormStrategy,
        windowSize: this.windowSize.val,
        allPatients: this.allPatients,
        currentPatternSize: this.somSize,
        trainingIter: this.trainingIter.val,
        showTop: this.showTop.val,
      }
    },

    async showPattern(patientId, month, start) {
      // a similar pattern was chosen: show its person and month, and frame it
      this.currentPatient = patientId
      this.selection = { patientId, starts: [start] }
      await this.loadMonths(month)
    },

    async changeCurrentPatient(patientId, cell = null) {
      // another person in the pixel chart; with a cell, framing the sequences of that cell
      this.currentPatient = patientId
      if (cell) {
        this.selection = { cell }
      }
      await this.loadMonths()
    },

    async loadPatients() {
      const responseData = await request('/patients')
      this.patients = responseData.patients
    },

    async loadMonths(month = null) {
      // the months with data of the current person; shows the given month if it has data, else the first.
      // Returns whether they could be loaded; if not, the pixel chart gives way to the reason
      let responseData
      try {
        responseData = await request('/patients/' + this.currentPatient)
      } catch (error) {
        console.error(error)
        this.error = error.message
        this.month = null
        return false
      }
      this.error = null
      this.months = responseData.available_months
      this.month = this.months.includes(month) ? month : this.months[0]
      this.pixelChartId++
      return true
    },

    async revertHistory(i) {
      const entry = this.historyObject[i]

      // DATA
      this.currentPatient = entry.currentPatient
      this.currentAttribute = entry.currentAttribute

      // Data Processing
      this.timeGranularity.val = entry.timeGranularity
      this.seqLen.val = entry.seqLen

      // Pixel
      this.colorScale = entry.colorScale

      // Pattern Explorer
      this.currentNormStrategy = entry.currentNormStrategy
      this.windowSize.val = entry.windowSize
      this.allPatients = entry.allPatients
      this.somSize = entry.currentPatternSize
      this.trainingIter.val = entry.trainingIter

      // Similar Patterns
      this.showTop.val = entry.showTop

      // show pattern explorer
      this.showPatternExplorer = entry.showPatternExplorer
      this.tab = entry.showPatternExplorer ? 0 : 1

      // reload the charts with these settings
      this.applied = this.draftSettings()
      this.selection = null
      this.patternExplorerId++
      this.similarPatternsId++
      await this.loadMonths(entry.month)
    },

    updateHistory() {
      this.historyObject.push({
        currentPatient: this.currentPatient,
        month: this.month,
        showPatternExplorer: this.showPatternExplorer,
        ...this.applied,
      })
    },

    changeSelectedCell(cell) {
      // a cell of the Pattern Explorer was selected: frame its sequences in the pixel chart
      this.selection = { cell }
      this.pixelChartId++
    },

    submitChanges() {
      // the charts take over the settings of the controls
      this.showPatternExplorer = this.tab === 0
      this.applied = this.draftSettings()
      this.selection = null

      this.patternExplorerId++
      this.pixelChartId++
      this.similarPatternsId++
      this.updateHistory()
    },

    formatIterations(value) {
      // the slider counts in hundreds; the SOM trains value * 100 iterations
      const iterations = value * 100
      return iterations >= 1000 ? iterations / 1000 + 'k' : String(iterations)
    },

    changeMonth(month) {
      this.month = month
      this.pixelChartId++
    },
  },
}
</script>
<style>
/* in Vuetify's override layer, so its utility classes (pa-0, mt-3, ...) still win, as in Vuetify 2 */
@layer vuetify-overrides {
  .v-slider-track__tick-label {
    font-size: 8px;
  }

  /* center every tick label below its tick, so the four labels fit next to each other */
  .sideBar .v-slider.v-input--horizontal .v-slider-track__tick .v-slider-track__tick-label {
    transform: translateX(-50%);
  }

  /* less space around the sliders, so the tracks keep the width they had in Vuetify 2 */
  .sideBar .v-slider.v-input--horizontal {
    margin-inline: 0;
  }

  .sideBar .v-slider .v-input__prepend {
    margin-inline-end: 4px;
  }

  /* labels on two lines and of one width: the sliders start aligned, and their scales have room for the tick labels */
  .sideBar .v-slider .v-input__prepend .v-label {
    width: 70px;
    margin-inline-end: 0;
    font-size: 14px;
    line-height: 1.2;
    white-space: normal;
  }

  /* room on both sides: at its minimum a thumb stays off the label, at its maximum it stays inside the sidebar with its value */
  .sideBar .v-slider .v-input__control {
    margin-inline: 12px 20px;
  }

  /* the time granularity slider shows no value above its thumb; only the thumb needs room */
  .sideBar .v-slider.granularity-slider .v-input__control {
    margin-inline-end: 12px;
  }

  .control-panel-font {
    align-items: center;
    font-size: 15px;
    border-bottom: 1px solid rgba(0, 0, 0, 0.1);
    display: flex;
    font-weight: 500;
    height: 40px;
  }

  /* the sidebar is a column; the submit button sits at its bottom, below the settings */
  .sideBar {
    border-right: 1px solid rgba(0, 0, 0, 0.1);
    background: #fafafa;
    height: calc(100vh - 50px);
    display: flex;
    flex-direction: column;
    /* on low screens the settings scroll within the sidebar, so the submit button stays reachable */
    overflow-y: auto;
  }

  #left-pane,
  #bottom-left-pane {
    display: flex;
    flex: 1;
    flex-direction: column;
  }

  /* Vuetify 4 rows grow by default; here they keep their height */
  #left-pane > .v-row,
  #bottom-left-pane > .v-row,
  #bottom-left-pane > .v-window {
    flex: none;
  }

  .submit-row {
    margin-top: auto;
    padding-bottom: 30px;
  }

  /* the rows reach 12 px past the sidebar; clip them, so that focusing a slider cannot scroll the sidebar sideways */
  #left-pane {
    padding-left: 5px;
    padding-top: 5px;
    overflow-x: clip;
  }

  .settings-window {
    margin-top: 25px;
    background-color: transparent !important;
    overflow: clip;
  }
}
</style>
