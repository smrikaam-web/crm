<template>
  <SettingsLayoutBase>
    <template #title>
      <div class="flex items-center gap-2">
        <Button
          variant="ghost"
          icon-left="lucide-chevron-left"
          :label="__('JustCall Settings')"
          size="md"
          class="cursor-pointer -ml-4 hover:bg-transparent text-2xl-semibold hover:opacity-70 !pr-0 !justify-start"
          @click="emit('updateStep', 'telephony-settings')"
        />
        <Badge
          v-if="settings.doc?.connection_status === 'Connected'"
          :label="__('Connected')"
          variant="subtle"
          theme="green"
        />
        <Badge
          v-else-if="settings.doc?.connection_status === 'Failed'"
          :label="__('Connection Failed')"
          variant="subtle"
          theme="red"
        />
      </div>
    </template>

    <template #header-actions>
      <div v-if="settings.doc" class="flex items-center gap-2">
        <Button
          :label="__('Test Connection')"
          variant="subtle"
          :loading="testingConnection"
          @click="runTestConnection"
        />
        <Button
          v-if="settings.doc.enabled"
          :label="__('Disable')"
          variant="subtle"
          @click="toggleEnabled(0)"
        />
        <Button
          v-else
          :label="__('Enable')"
          variant="solid"
          @click="toggleEnabled(1)"
        />
        <Button
          variant="solid"
          :label="__('Save')"
          :loading="settings.save.loading"
          :disabled="!isDirty"
          @click="saveSettings"
        />
      </div>
    </template>

    <template #content>
      <div v-if="settings.doc" class="space-y-6 pb-8">
        <!-- Credentials -->
        <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
          <FormControl
            v-model="settings.doc.api_key"
            :label="__('API Key')"
            type="text"
            placeholder="JustCall API Key"
            autocomplete="off"
          />
          <Password
            v-model="settings.doc.api_secret"
            :label="__('API Secret')"
            placeholder="************"
          />
          <FormControl
            v-model="settings.doc.account_identifier"
            :label="__('Account / Workspace Identifier (Optional)')"
            type="text"
            placeholder="Workspace / Account ID"
          />
          <FormControl
            v-model="settings.doc.default_outbound_number"
            :label="__('Default Outbound Number')"
            type="text"
            placeholder="+1XXXXXXXXXX"
          />
        </div>

        <!-- Status & Webhook -->
        <div
          class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div class="text-p-base-medium text-ink-gray-8">
                {{ __('Webhook Endpoint') }}
              </div>
              <div class="text-p-sm text-ink-gray-5">
                {{
                  __(
                    'Configure this URL in JustCall Dashboard -> APIs & Webhooks for call.initiated, call.incoming, call.answered, call.completed, call.missed, and call.voicemail.',
                  )
                }}
              </div>
            </div>
            <Badge
              :label="settings.doc.webhook_status || 'Not Configured'"
              variant="subtle"
              :theme="
                settings.doc.webhook_status === 'Active' ? 'green' : 'gray'
              "
            />
          </div>
          <div class="flex items-center gap-2">
            <FormControl
              :modelValue="webhookUrl"
              type="text"
              class="flex-1"
              :disabled="true"
            />
            <Button
              :label="__('Copy URL')"
              variant="subtle"
              icon-left="lucide-copy"
              @click="copyWebhookUrl"
            />
          </div>
          <div
            v-if="settings.doc.last_successful_test"
            class="text-xs text-ink-gray-5"
          >
            {{ __('Last successful connection test:') }}
            {{ settings.doc.last_successful_test }}
          </div>
        </div>

        <!-- Phone Numbers Sync -->
        <div class="space-y-3">
          <div class="flex items-center justify-between">
            <div>
              <div class="text-p-base-medium text-ink-gray-8">
                {{ __('JustCall Phone Numbers') }}
              </div>
              <div class="text-p-sm text-ink-gray-5">
                {{
                  __(
                    'Synchronize available numbers and confirmed capabilities from your JustCall account.',
                  )
                }}
              </div>
            </div>
            <Button
              :label="__('Sync Numbers')"
              variant="subtle"
              icon-left="lucide-refresh-cw"
              :loading="syncingNumbers"
              @click="syncNumbers"
            />
          </div>

          <div
            v-if="numbers.length"
            class="overflow-x-auto rounded-lg border border-outline-gray-2"
          >
            <table class="w-full text-left text-xs">
              <thead class="bg-surface-gray-1 text-ink-gray-6">
                <tr>
                  <th class="px-3 py-2">{{ __('Phone Number') }}</th>
                  <th class="px-3 py-2">{{ __('Country') }}</th>
                  <th class="px-3 py-2">{{ __('Type') }}</th>
                  <th class="px-3 py-2">{{ __('Provider') }}</th>
                  <th class="px-3 py-2">{{ __('Capabilities') }}</th>
                  <th class="px-3 py-2">{{ __('Status') }}</th>
                  <th class="px-3 py-2 text-right">{{ __('Actions') }}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-gray-2">
                <tr v-for="num in numbers" :key="num.name">
                  <td class="px-3 py-2 font-medium text-ink-gray-9">
                    <div>{{ num.phone_number }}</div>
                    <div
                      v-if="num.friendly_name"
                      class="text-[11px] text-ink-gray-5"
                    >
                      {{ num.friendly_name }}
                    </div>
                  </td>
                  <td class="px-3 py-2">{{ num.country || '-' }}</td>
                  <td class="px-3 py-2">{{ num.number_type || '-' }}</td>
                  <td class="px-3 py-2">{{ num.provider || 'JustCall' }}</td>
                  <td class="px-3 py-2 space-x-1">
                    <Badge
                      v-if="num.supports_outgoing"
                      :label="__('Outbound')"
                      variant="subtle"
                      theme="blue"
                    />
                    <Badge
                      v-if="num.supports_incoming"
                      :label="__('Inbound')"
                      variant="subtle"
                      theme="green"
                    />
                    <span
                      v-if="!num.supports_outgoing && !num.supports_incoming"
                      class="text-ink-gray-4"
                    >
                      {{ __('Unconfirmed') }}
                    </span>
                  </td>
                  <td class="px-3 py-2 space-x-1">
                    <Badge
                      :label="num.is_active ? __('Active') : __('Disabled')"
                      variant="subtle"
                      :theme="num.is_active ? 'green' : 'gray'"
                    />
                    <Badge
                      v-if="num.is_default"
                      :label="__('Default')"
                      variant="subtle"
                      theme="amber"
                    />
                  </td>
                  <td class="px-3 py-2 text-right space-x-2">
                    <Button
                      v-if="!num.is_default"
                      size="sm"
                      variant="subtle"
                      :label="__('Set Default')"
                      @click="makeDefault(num.name)"
                    />
                    <Button
                      size="sm"
                      variant="subtle"
                      :label="num.is_active ? __('Disable') : __('Enable')"
                      @click="toggleNumber(num)"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div
            v-else
            class="rounded-lg border border-dashed border-outline-gray-3 p-4 text-center text-xs text-ink-gray-5"
          >
            {{
              __(
                'No JustCall numbers synced yet. Save credentials and click Sync Numbers.',
              )
            }}
          </div>
        </div>
      </div>
    </template>
  </SettingsLayoutBase>
</template>

<script setup>
import Password from '@/components/Controls/Password.vue'
import SettingsLayoutBase from '@/components/Layouts/SettingsLayoutBase.vue'
import { bumpJustCallNumbersVersion, setEnabled } from '@/composables/telephony'
import { call, createDocumentResource, toast } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'

const emit = defineEmits(['updateStep'])

const settings = createDocumentResource({
  doctype: 'CRM JustCall Settings',
  name: 'CRM JustCall Settings',
  auto: true,
})

const numbers = ref([])
const testingConnection = ref(false)
const syncingNumbers = ref(false)

const isDirty = computed(() => {
  if (!settings.doc || !settings.originalDoc) return false
  return JSON.stringify(settings.doc) !== JSON.stringify(settings.originalDoc)
})

const webhookUrl = computed(() => {
  return (
    settings.doc?.webhook_url ||
    `${window.location.origin}/api/method/crm.integrations.justcall.api.webhook`
  )
})

async function loadNumbers() {
  try {
    numbers.value =
      (await call('crm.integrations.justcall.api.get_all_numbers')) || []
  } catch {
    numbers.value = []
  }
}

async function saveSettings() {
  try {
    await settings.save.submit()
    setEnabled('justcall', Boolean(settings.doc?.enabled))
    toast.success(__('JustCall settings saved'))
  } catch (err) {
    toast.error(err?.messages?.[0] || __('Failed to save JustCall settings'))
  }
}

async function toggleEnabled(val) {
  settings.doc.enabled = val
  await saveSettings()
}

async function runTestConnection() {
  if (isDirty.value) {
    await saveSettings()
  }
  testingConnection.value = true
  try {
    const res = await call('crm.integrations.justcall.api.test_connection')
    await settings.reload()
    if (res?.ok) {
      toast.success(res.message || __('JustCall connection verified'))
      if (!numbers.value.length && res.numbers_found > 0) {
        await syncNumbers()
      }
    } else {
      toast.error(res?.message || __('JustCall connection failed'))
    }
  } catch (err) {
    toast.error(err?.messages?.[0] || __('JustCall connection test failed'))
  } finally {
    testingConnection.value = false
  }
}

async function syncNumbers() {
  if (isDirty.value) {
    await saveSettings()
  }
  syncingNumbers.value = true
  try {
    const res = await call('crm.integrations.justcall.api.sync_phone_numbers')
    numbers.value = res?.numbers || []
    await settings.reload()
    bumpJustCallNumbersVersion()
    toast.success(
      __('Synchronized {0} JustCall phone number(s)', [res?.synced_count || 0]),
    )
  } catch (err) {
    toast.error(err?.messages?.[0] || __('Failed to sync JustCall numbers'))
  } finally {
    syncingNumbers.value = false
  }
}

async function makeDefault(name) {
  try {
    await call('crm.integrations.justcall.api.set_default_number', {
      number_name: name,
    })
    await Promise.all([loadNumbers(), settings.reload()])
    bumpJustCallNumbersVersion()
    toast.success(__('Default JustCall outbound number updated'))
  } catch (err) {
    toast.error(err?.messages?.[0] || __('Failed to update default number'))
  }
}

async function toggleNumber(num) {
  try {
    await call('crm.integrations.justcall.api.toggle_number_status', {
      number_name: num.name,
      is_active: num.is_active ? 0 : 1,
    })
    await loadNumbers()
    bumpJustCallNumbersVersion()
    toast.success(__('JustCall number status updated'))
  } catch (err) {
    toast.error(err?.messages?.[0] || __('Failed to update number status'))
  }
}

async function copyWebhookUrl() {
  try {
    await navigator.clipboard.writeText(webhookUrl.value)
    toast.success(__('Webhook URL copied'))
  } catch {
    toast.error(__('Unable to copy webhook URL'))
  }
}

onMounted(() => {
  loadNumbers()
})
</script>
