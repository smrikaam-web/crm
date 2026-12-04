<template>
  <LayoutHeader>
    <template #left-header>
      <ViewBreadcrumbs v-model="viewControls" routeName="Call Logs" />
    </template>
    <template #right-header>
      <CustomActions
        v-if="callLogsListView?.customListActions"
        :actions="callLogsListView.customListActions"
      />
      <Button
        variant="solid"
        :label="__('Create')"
        iconLeft="lucide-plus"
        @click="createCallLog"
      />
    </template>
  </LayoutHeader>
  <ViewControls
    ref="viewControls"
    v-model="callLogs"
    v-model:loadMore="loadMore"
    v-model:resizeColumn="triggerResize"
    v-model:updatedPageCount="updatedPageCount"
    doctype="CRM Call Log"
  />
  <div
    class="mx-3 sm:mx-5 mb-2 flex flex-wrap items-center gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-3 py-2 text-xs"
  >
    <select
      v-model="quickFilters.telephony_medium"
      class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-xs"
      @change="applyQuickFilters"
    >
      <option value="">{{ __('All Providers') }}</option>
      <option value="Twilio">Twilio</option>
      <option value="JustCall">JustCall</option>
      <option value="Exotel">Exotel</option>
      <option value="Manual">Manual</option>
    </select>
    <select
      v-model="quickFilters.type"
      class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-xs"
      @change="applyQuickFilters"
    >
      <option value="">{{ __('All Directions') }}</option>
      <option value="Incoming">{{ __('Incoming') }}</option>
      <option value="Outgoing">{{ __('Outgoing') }}</option>
    </select>
    <select
      v-model="quickFilters.status"
      class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-xs"
      @change="applyQuickFilters"
    >
      <option value="">{{ __('All Statuses') }}</option>
      <option value="Initiated">Initiated</option>
      <option value="Ringing">Ringing</option>
      <option value="In Progress">In Progress</option>
      <option value="Completed">Completed</option>
      <option value="Failed">Failed</option>
      <option value="Busy">Busy</option>
      <option value="No Answer">No Answer</option>
      <option value="Canceled">Canceled</option>
    </select>
    <input
      v-model="quickFilters.phone"
      type="text"
      :placeholder="__('Filter phone number')"
      class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-xs"
      @keydown.enter.prevent="applyQuickFilters"
      @blur="applyQuickFilters"
    />
    <input
      v-model="quickFilters.date"
      type="date"
      class="rounded border border-outline-gray-2 bg-surface-white px-2 py-1 text-xs"
      @change="applyQuickFilters"
    />
    <Button
      v-if="hasQuickFilters"
      size="sm"
      variant="ghost"
      :label="__('Clear')"
      @click="clearQuickFilters"
    />
  </div>
  <CallLogsListView
    v-if="callLogs.data && rows.length"
    ref="callLogsListView"
    v-model="callLogs.data.page_length_count"
    v-model:list="callLogs"
    :rows="rows"
    :columns="columns"
    :options="{
      showTooltip: false,
      resizeColumn: true,
      rowCount: callLogs.data.row_count,
      totalCount: callLogs.data.total_count,
    }"
    @showCallLog="showCallLog"
    @loadMore="() => loadMore++"
    @columnWidthUpdated="() => triggerResize++"
    @updatePageCount="(count) => (updatedPageCount = count)"
    @applyFilter="(data) => viewControls.applyFilter(data)"
    @applyLikeFilter="(data) => viewControls.applyLikeFilter(data)"
    @likeDoc="(data) => viewControls.likeDoc(data)"
    @selectionsChanged="
      (selections) => viewControls.updateSelections(selections)
    "
  />
  <EmptyState
    v-else-if="callLogs.data && !rows.length"
    name="Call Logs"
    :icon="PhoneIcon"
    :title="__('No call logs yet')"
    :description="
      __(
        'Calls made through Twilio or Exotel are logged here, along with calls you log by hand on a lead or deal.',
      )
    "
    :filtered="!!Object.keys(callLogs.params?.filters || {}).length"
    docsLink="https://docs.frappe.io/crm/call-log"
    @create="createCallLog()"
  />
  <CallLogDetailModal
    v-model="showCallLogDetailModal"
    v-model:callLog="callLog"
  />
</template>

<script setup>
import ViewBreadcrumbs from '@/components/ViewBreadcrumbs.vue'
import CustomActions from '@/components/CustomActions.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import LayoutHeader from '@/components/LayoutHeader.vue'
import ViewControls from '@/components/ViewControls.vue'
import CallLogsListView from '@/components/ListViews/CallLogsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import CallLogDetailModal from '@/components/Modals/CallLogDetailModal.vue'
import { useDoctypeModal } from '@/composables/doctypeModal'
import { getCallLogDetail } from '@/utils/callLog'
import { globalStore } from '@/stores/global'
import { useTelemetry } from '@framework/ui/telemetry'
import { createResource } from 'frappe-ui'
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'

const callLogsListView = ref(null)

// callLogs data is loaded in the ViewControls component
const callLogs = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)
const viewControls = ref(null)
const quickFilters = ref({
  telephony_medium: '',
  type: '',
  status: '',
  phone: '',
  date: '',
})

const hasQuickFilters = computed(() =>
  Object.values(quickFilters.value).some((v) => Boolean(v && String(v).trim())),
)

function applyQuickFilters() {
  if (!callLogs.value?.params) return
  const nextFilters = { ...(callLogs.value.params.filters || {}) }
  delete nextFilters.telephony_medium
  delete nextFilters.type
  delete nextFilters.status
  delete nextFilters.creation
  delete nextFilters.from

  if (quickFilters.value.telephony_medium) {
    nextFilters.telephony_medium = quickFilters.value.telephony_medium
  }
  if (quickFilters.value.type) {
    nextFilters.type = quickFilters.value.type
  }
  if (quickFilters.value.status) {
    nextFilters.status = quickFilters.value.status
  }
  if (quickFilters.value.phone && quickFilters.value.phone.trim()) {
    nextFilters.from = ['like', `%${quickFilters.value.phone.trim()}%`]
  }
  if (quickFilters.value.date) {
    nextFilters.creation = ['>=', `${quickFilters.value.date} 00:00:00`]
  }

  callLogs.value.params.filters = nextFilters
  callLogs.value.reload?.()
}

function clearQuickFilters() {
  quickFilters.value = {
    telephony_medium: '',
    type: '',
    status: '',
    phone: '',
    date: '',
  }
  applyQuickFilters()
}

const rows = computed(() => {
  if (
    !callLogs.value?.data?.data ||
    !['list', 'group_by'].includes(callLogs.value.data.view_type)
  )
    return []
  return callLogs.value?.data.data.map((callLog) => {
    let _rows = {}
    callLogs.value?.data.rows.forEach((row) => {
      _rows[row] = getCallLogDetail(row, callLog, callLogs.value?.data.columns)
    })
    return _rows
  })
})

const columns = computed(() => {
  let _columns = callLogs.value?.data?.columns || []

  // Set align right for last column
  if (_columns.length) {
    _columns = _columns.map((col, index) => {
      if (index === _columns.length - 1) {
        return { ...col, align: 'right' }
      }
      return col
    })
  }

  return _columns
})

const showCallLogDetailModal = ref(false)
const callLog = ref({})

function showCallLog(name) {
  showCallLogDetailModal.value = true
  callLog.value = createResource({
    url: 'crm.fcrm.doctype.crm_call_log.crm_call_log.get_call_log',
    params: { name },
    cache: ['call_log', name],
    auto: true,
  })
}

const { showModal } = useDoctypeModal()
const { capture } = useTelemetry()

function createCallLog() {
  showModal({
    doctype: 'CRM Call Log',
    title: 'Call Log',
    callbacks: {
      afterInsert: () => {
        capture('call_log_created')
        callLogs.value.reload()
      },
    },
  })
}

const openCallLogFromURL = () => {
  const searchParams = new URLSearchParams(window.location.search)
  const callLogName = searchParams.get('open')

  if (callLogName) {
    showCallLog(callLogName)
    searchParams.delete('open')
    window.history.replaceState(null, '', window.location.pathname)
  }
}

const { $socket } = globalStore()

const handleCallUpdated = () => {
  callLogs.value?.reload?.()
}

onMounted(() => {
  openCallLogFromURL()
  if ($socket) {
    $socket.on('crm:call_updated', handleCallUpdated)
  }
})

onBeforeUnmount(() => {
  if ($socket) {
    $socket.off('crm:call_updated', handleCallUpdated)
  }
})
</script>
