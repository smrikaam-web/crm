<template>
  <div>
    <!-- Active Outbound / Status Popup -->
    <div
      v-if="showCallPopup"
      class="fixed bottom-4 right-4 z-50 w-80 rounded-xl border border-outline-gray-2 bg-surface-gray-10 p-4 text-ink-gray-2 shadow-2xl"
    >
      <div class="flex items-start justify-between gap-2">
        <div>
          <div class="text-xs font-medium text-ink-gray-5">
            {{ __('JustCall') }} · {{ fromNumber || __('Outbound') }}
          </div>
          <div class="text-sm font-semibold text-ink-white mt-0.5">
            {{ toNumber }}
          </div>
        </div>
        <Badge
          :label="__(displayStatus)"
          variant="subtle"
          :theme="statusTheme"
        />
      </div>

      <div
        class="mt-3 flex items-center justify-between text-xs text-ink-gray-5"
      >
        <span>{{ __('Duration') }}</span>
        <span class="font-mono text-sm text-ink-white">{{
          formattedDuration
        }}</span>
      </div>

      <div
        v-if="errorMessage"
        class="mt-2 rounded bg-red-950/60 p-2 text-xs text-red-300"
      >
        {{ errorMessage }}
      </div>

      <div
        v-if="infoMessage"
        class="mt-2 rounded bg-blue-950/60 p-2 text-xs text-blue-200"
      >
        {{ infoMessage }}
      </div>

      <div class="mt-3 flex items-center justify-end gap-2">
        <a
          v-if="dialerUrl && popupBlocked"
          :href="dialerUrl"
          target="JustCallDialer"
          rel="noopener noreferrer"
          class="inline-flex items-center rounded bg-blue-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-blue-500"
        >
          {{ __('Open Dialer') }}
        </a>
        <Button
          v-if="callId"
          size="sm"
          variant="subtle"
          :label="__('Refresh Status')"
          @click="pollStatus"
        />
        <Button
          size="sm"
          variant="subtle"
          :label="__('Close')"
          @click="closePopup"
        />
      </div>
    </div>

    <!-- Incoming Call Notification Banner -->
    <div
      v-if="incomingCall"
      class="fixed top-4 right-4 z-50 w-80 rounded-xl border border-outline-gray-2 bg-surface-white p-4 shadow-2xl dark:bg-surface-gray-8"
    >
      <div class="flex items-start justify-between gap-2">
        <div>
          <div
            class="text-xs font-semibold uppercase tracking-wide text-green-600"
          >
            {{ __('Incoming JustCall') }}
          </div>
          <div
            class="mt-1 text-sm font-bold text-ink-gray-9 dark:text-ink-white"
          >
            {{
              incomingCall.matched_record?.full_name ||
              incomingCall.matched_record?.lead_name ||
              incomingCall.contact_number
            }}
          </div>
          <div class="text-xs text-ink-gray-5">
            {{ __('From:') }} {{ incomingCall.contact_number }} ·
            {{ __('To:') }}
            {{ incomingCall.business_number || '-' }}
          </div>
        </div>
        <Button
          icon="lucide-x"
          variant="ghost"
          size="sm"
          @click="incomingCall = null"
        />
      </div>
      <div class="mt-3 flex items-center justify-end gap-2">
        <Button
          v-if="incomingCall.matched_record"
          size="sm"
          variant="solid"
          :label="__('Open Record')"
          @click="openMatchedRecord"
        />
        <Button
          size="sm"
          variant="subtle"
          :label="__('Dismiss')"
          @click="incomingCall = null"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { globalStore } from '@/stores/global'
import {
  buildJustCallDialerUrl,
  openJustCallDialerPopup,
} from '@/utils/justcallDialer'
import { Badge, Button, call, toast } from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const { $socket } = globalStore()

const showCallPopup = ref(false)
const callId = ref('')
const fromNumber = ref('')
const toNumber = ref('')
const callStatus = ref('Initiated')
const durationSeconds = ref(0)
const errorMessage = ref('')
const infoMessage = ref('')
const dialerUrl = ref('')
const popupBlocked = ref(false)
const incomingCall = ref(null)

let durationTimer = null
let pollTimer = null

const terminalStates = new Set([
  'Completed',
  'Failed',
  'Busy',
  'No Answer',
  'Canceled',
])

const displayStatus = computed(() => {
  if (callStatus.value === 'In Progress') return 'Connected'
  return callStatus.value
})

const statusTheme = computed(() => {
  if (callStatus.value === 'In Progress' || callStatus.value === 'Completed') {
    return 'green'
  }
  if (callStatus.value === 'Failed' || callStatus.value === 'Busy') {
    return 'red'
  }
  return 'blue'
})

const formattedDuration = computed(() => {
  const mins = String(Math.floor(durationSeconds.value / 60)).padStart(2, '0')
  const secs = String(durationSeconds.value % 60).padStart(2, '0')
  return `${mins}:${secs}`
})

function startTimers() {
  stopTimers()
  durationTimer = setInterval(() => {
    if (!terminalStates.has(callStatus.value)) {
      durationSeconds.value += 1
    }
  }, 1000)
  pollTimer = setInterval(() => {
    if (callId.value && !terminalStates.has(callStatus.value)) {
      pollStatus()
    }
  }, 4000)
}

function stopTimers() {
  if (durationTimer) clearInterval(durationTimer)
  if (pollTimer) clearInterval(pollTimer)
  durationTimer = null
  pollTimer = null
}

function isCallInProgress() {
  return showCallPopup.value && !terminalStates.has(callStatus.value)
}

function setup() {
  // No client-side secret initialization needed; server handles JustCall auth
}

async function makeOutgoingCall(number, selectedFromNumber = '', reference = null) {
  if (!number) return
  const builtUrl = buildJustCallDialerUrl(number)
  if (!builtUrl) {
    showCallPopup.value = true
    toNumber.value = number
    fromNumber.value = selectedFromNumber || ''
    callStatus.value = 'Failed'
    errorMessage.value = __(
      'Please enter a valid phone number (7 to 15 digits) in E.164 format.',
    )
    infoMessage.value = ''
    dialerUrl.value = ''
    popupBlocked.value = false
    toast.error(errorMessage.value)
    return
  }

  // Open the JustCall Slim Dialer synchronously from the click gesture to avoid popup blocking
  const popupResult = openJustCallDialerPopup(builtUrl)

  showCallPopup.value = true
  toNumber.value = number
  fromNumber.value = selectedFromNumber || ''
  callStatus.value = 'Initiating'
  durationSeconds.value = 0
  errorMessage.value = ''
  infoMessage.value = popupResult.blocked
    ? __(
        'Browser blocked the JustCall popup. Allow popups or click "Open Dialer" below.',
      )
    : __(
        'JustCall dialer opened. Sign in to JustCall if prompted to place the call.',
      )
  dialerUrl.value = builtUrl
  popupBlocked.value = popupResult.blocked
  callId.value = ''

  if (popupResult.blocked) {
    toast.warning(infoMessage.value)
  }

  try {
    const res = await call('crm.integrations.justcall.api.initiate_call', {
      to_number: number,
      from_number: selectedFromNumber || undefined,
      reference_doctype: reference?.doctype || undefined,
      reference_docname: reference?.docname || undefined,
    })
    if (!res?.ok) {
      try {
        popupResult.popup?.close?.()
      } catch {
        // ignore cross-origin close errors
      }
      callStatus.value = 'Failed'
      infoMessage.value = ''
      dialerUrl.value = ''
      popupBlocked.value = false
      errorMessage.value =
        res?.message || __('JustCall call initiation failed.')
      toast.error(errorMessage.value)
      return
    }
    callId.value = res.call_id
    fromNumber.value = res.from || fromNumber.value
    dialerUrl.value = res.dialer_url || builtUrl
    callStatus.value = res.status || 'Initiated'
    startTimers()
  } catch (err) {
    try {
      popupResult.popup?.close?.()
    } catch {
      // ignore cross-origin close errors
    }
    callStatus.value = 'Failed'
    infoMessage.value = ''
    dialerUrl.value = ''
    popupBlocked.value = false
    errorMessage.value =
      err?.messages?.[0] ||
      err?.message ||
      __('Unable to initiate JustCall call.')
    toast.error(errorMessage.value)
  }
}

async function pollStatus() {
  if (!callId.value) return
  try {
    const res = await call('crm.integrations.justcall.api.get_call_status', {
      call_id: callId.value,
    })
    if (res?.status) {
      callStatus.value = res.status
      if (res.duration) durationSeconds.value = Number(res.duration)
      if (terminalStates.has(callStatus.value)) {
        stopTimers()
      }
    }
  } catch {
    // Non-blocking poll
  }
}

function closePopup() {
  stopTimers()
  showCallPopup.value = false
}

function openMatchedRecord() {
  const rec = incomingCall.value?.matched_record
  if (!rec) return
  if (rec.doctype === 'Contact') {
    router.push({ name: 'Contact', params: { contactId: rec.name } })
  } else if (rec.doctype === 'CRM Lead') {
    router.push({ name: 'Lead', params: { leadId: rec.name } })
  }
  incomingCall.value = null
}

function onStatusEvent(payload) {
  if (payload?.call_id && payload.call_id === callId.value) {
    callStatus.value = payload.status || callStatus.value
    if (payload.duration) durationSeconds.value = Number(payload.duration)
    if (terminalStates.has(callStatus.value)) stopTimers()
  }
}

function onIncomingEvent(payload) {
  incomingCall.value = payload || null
}

onMounted(() => {
  $socket.on('justcall_call_status', onStatusEvent)
  $socket.on('justcall_incoming_call', onIncomingEvent)
})

onBeforeUnmount(() => {
  stopTimers()
  $socket.off('justcall_call_status', onStatusEvent)
  $socket.off('justcall_incoming_call', onIncomingEvent)
})

defineExpose({
  setup,
  makeOutgoingCall,
  isCallInProgress,
})
</script>
