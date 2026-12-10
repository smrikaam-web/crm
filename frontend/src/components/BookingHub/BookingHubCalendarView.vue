<template>
  <div
    class="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm dark:border-surface-gray-7 dark:bg-surface-gray-8"
  >
    <!-- Calendar Top Bar -->
    <div
      class="mb-5 flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-4 dark:border-surface-gray-7"
    >
      <div class="flex items-center gap-3">
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-xl border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-700 shadow-sm transition hover:bg-gray-50 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
          @click="$emit('back')"
        >
          <span>←</span>
          <span>{{ __('Back to Booking Hub') }}</span>
        </button>
        <div>
          <h2 class="text-base font-bold text-gray-900 dark:text-ink-white">
            {{ monthLabel }}
          </h2>
          <p class="text-[11px] text-gray-500 dark:text-ink-gray-4">
            {{
              __(
                'Dates with a red indicator have scheduled appointments. Click a date to view all appointments.',
              )
            }}
            <span v-if="timezone">({{ timezone }})</span>
          </p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <button
          type="button"
          class="rounded-xl border border-gray-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-gray-700 shadow-sm hover:bg-gray-50 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
          @click="goToToday"
        >
          {{ __('Today') }}
        </button>
        <button
          type="button"
          title="Previous Month"
          class="flex size-8 items-center justify-center rounded-xl border border-gray-200 bg-white text-gray-700 shadow-sm hover:bg-gray-50 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
          @click="navigateMonth(-1)"
        >
          ‹
        </button>
        <button
          type="button"
          title="Next Month"
          class="flex size-8 items-center justify-center rounded-xl border border-gray-200 bg-white text-gray-700 shadow-sm hover:bg-gray-50 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
          @click="navigateMonth(1)"
        >
          ›
        </button>
      </div>
    </div>

    <!-- Weekday Headers -->
    <div class="mb-2 grid grid-cols-7 gap-2 text-center">
      <div
        v-for="dayName in ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']"
        :key="dayName"
        class="py-1 text-xs font-bold uppercase tracking-wider text-gray-400"
      >
        {{ dayName }}
      </div>
    </div>

    <!-- Calendar Grid -->
    <div v-if="loading" class="py-16 text-center text-xs text-gray-400">
      {{ __('Loading calendar appointments...') }}
    </div>
    <div v-else class="grid grid-cols-7 gap-2">
      <button
        v-for="cell in calendarCells"
        :key="cell.dateStr"
        type="button"
        class="relative flex h-20 flex-col items-start justify-between rounded-xl border p-2.5 text-left transition"
        :class="[
          cell.isSelected
            ? 'border-purple-600 bg-purple-50/70 ring-2 ring-purple-600/30 dark:bg-purple-950/40'
            : cell.inCurrentMonth
              ? 'border-gray-200 bg-white hover:border-purple-300 hover:bg-gray-50/60 dark:border-surface-gray-7 dark:bg-surface-gray-9'
              : 'border-gray-100 bg-gray-50/50 text-gray-400 dark:border-surface-gray-8 dark:bg-surface-gray-9/40',
        ]"
        @click="onDateClick(cell)"
      >
        <div class="flex w-full items-center justify-between">
          <span
            class="text-xs font-semibold"
            :class="[
              cell.isSelected
                ? 'text-purple-700 dark:text-purple-300'
                : cell.inCurrentMonth
                  ? 'text-gray-900 dark:text-ink-white'
                  : 'text-gray-400',
            ]"
          >
            {{ cell.day }}
          </span>

          <!-- Single Red Circular Indicator when 1+ appointments exist -->
          <span
            v-if="cell.hasAppointments"
            class="inline-block size-2.5 rounded-full bg-red-500 shadow-sm"
            :title="`${cell.appointmentCount} appointment(s)`"
          />
        </div>

        <div
          v-if="cell.hasAppointments"
          class="text-[10px] font-medium text-gray-500 dark:text-ink-gray-4"
        >
          {{ cell.appointmentCount }}
          {{ cell.appointmentCount === 1 ? __('appt') : __('appts') }}
        </div>
      </button>
    </div>

    <!-- Footer Status -->
    <div
      class="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 pt-3 text-xs text-gray-500 dark:border-surface-gray-7"
    >
      <div class="flex items-center gap-2">
        <span class="inline-block size-2.5 rounded-full bg-red-500" />
        <span>{{ __('Has appointments') }}</span>
      </div>
      <div v-if="emptyDateNotice" class="font-medium text-amber-600">
        {{ emptyDateNotice }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { call } from 'frappe-ui'
import {
  buildCalendarMonthGrid,
  formatMonthParam,
  shiftMonth,
} from '@/utils/bookingHub'

const props = defineProps({
  selectedDate: { type: String, default: '' },
  sourceId: { type: String, default: '' },
  timezone: { type: String, default: '' },
  refreshKey: { type: Number, default: 0 },
})

const emit = defineEmits(['back', 'select-date'])

const now = new Date()
const currentYear = ref(now.getFullYear())
const currentMonth = ref(now.getMonth())
const localSelectedDate = ref(props.selectedDate || '')
const appointmentCounts = ref({})
const loading = ref(false)
const emptyDateNotice = ref('')

const MONTH_NAMES = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
]

const monthLabel = computed(
  () => `${MONTH_NAMES[currentMonth.value]} ${currentYear.value}`,
)

const calendarCells = computed(() =>
  buildCalendarMonthGrid(
    currentYear.value,
    currentMonth.value,
    appointmentCounts.value,
    localSelectedDate.value,
  ),
)

watch(
  () => props.selectedDate,
  (val) => {
    localSelectedDate.value = val || ''
    if (val) {
      const m = val.match(/^(\d{4})-(\d{2})-\d{2}$/)
      if (m) {
        currentYear.value = parseInt(m[1], 10)
        currentMonth.value = parseInt(m[2], 10) - 1
      }
    }
  },
)

watch(
  () => [props.sourceId, props.timezone, props.refreshKey],
  () => {
    fetchCalendarData()
  },
)

onMounted(() => {
  fetchCalendarData()
})

async function fetchCalendarData() {
  loading.value = true
  emptyDateNotice.value = ''
  try {
    const res = await call('crm.api.booking_hub.get_calendar_appointments', {
      month: formatMonthParam(currentYear.value, currentMonth.value),
      source_id: props.sourceId && props.sourceId !== 'All' ? props.sourceId : '',
      timezone: props.timezone || '',
    })
    appointmentCounts.value = res?.dates || {}
  } catch (err) {
    console.error('Error fetching calendar appointments:', err)
    appointmentCounts.value = {}
  } finally {
    loading.value = false
  }
}

function navigateMonth(delta) {
  const next = shiftMonth(currentYear.value, currentMonth.value, delta)
  currentYear.value = next.year
  currentMonth.value = next.month
  fetchCalendarData()
}

function goToToday() {
  const today = new Date()
  currentYear.value = today.getFullYear()
  currentMonth.value = today.getMonth()
  fetchCalendarData()
}

function onDateClick(cell) {
  localSelectedDate.value = cell.dateStr
  if (cell.hasAppointments) {
    emptyDateNotice.value = ''
    emit('select-date', cell.dateStr)
  } else {
    emptyDateNotice.value = `No appointments scheduled on ${cell.dateStr}.`
  }
}
</script>
