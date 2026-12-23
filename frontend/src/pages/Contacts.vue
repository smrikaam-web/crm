<template>
  <div
    class="flex h-full flex-col overflow-hidden bg-white dark:bg-surface-gray-9"
  >
    <!-- Header -->
    <header
      class="bg-white px-6 pt-4 pb-3 dark:bg-surface-gray-9"
    >
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div class="flex items-center gap-2.5">
          <ContactsIcon class="size-5 text-[#475569] dark:text-ink-gray-3" />
          <h1
            class="text-[22px] font-bold tracking-tight text-[#0f172a] dark:text-ink-white"
          >
            {{ __('Contacts') }}
          </h1>
        </div>

        <div class="flex flex-wrap items-center gap-2.5">
          <CustomActions
            v-if="contactsListView?.customListActions"
            :actions="contactsListView.customListActions"
          />
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg bg-[#082348] px-4 py-2 text-[13px] font-semibold text-white shadow-sm transition hover:bg-[#0c3164] active:scale-[0.99]"
            @click="showContactModal = true"
          >
            <LucidePlus class="size-4" />
            <span>{{ __('Create') }}</span>
          </button>
        </div>
      </div>

      <!-- Contacts Categorization Tabs -->
      <div class="mt-4 flex items-center">
        <div
          class="inline-flex items-end gap-1 rounded-t-xl bg-[#f4f7fb] p-1 pb-0 dark:bg-surface-gray-8"
        >
          <button
            v-for="tab in tabs"
            :key="tab.value"
            type="button"
            class="relative flex items-center gap-2 rounded-t-lg px-4 py-2.5 text-[13px] font-medium whitespace-nowrap transition-all duration-150 focus:outline-none"
            :class="[
              activeTab === tab.value
                ? 'bg-white text-[#0f172a] font-semibold border-b-2 border-[#1a73e8] shadow-2xs dark:bg-surface-gray-9 dark:text-ink-white'
                : 'text-[#475569] hover:text-[#0f172a] hover:bg-white/60 dark:text-ink-gray-4 dark:hover:text-ink-white',
            ]"
            @click="setTab(tab.value)"
          >
            <component
              :is="tabIcon(tab.value)"
              class="size-4 shrink-0"
              :class="
                activeTab === tab.value
                  ? 'text-[#1a73e8] dark:text-blue-400'
                  : 'text-[#64748b] dark:text-ink-gray-4'
              "
            />
            <span>{{ tab.label }}</span>
            <span
              class="inline-flex min-w-[1.5rem] items-center justify-center rounded-full px-2 py-0.5 text-[11px] font-bold leading-none transition-colors"
              :class="[
                activeTab === tab.value
                  ? 'bg-[#0d6efd] text-white'
                  : 'bg-[#e2e8f0] text-[#475569] dark:bg-surface-gray-7 dark:text-ink-gray-3',
              ]"
            >
              {{ tab.count }}
            </span>
          </button>
        </div>
      </div>
    </header>

    <!-- Main Content Card -->
    <div class="flex flex-1 min-h-0 flex-col px-6 pb-4">
      <div
        class="flex flex-1 min-h-0 flex-col overflow-hidden rounded-b-xl rounded-tr-xl border border-slate-200/80 bg-white dark:border-outline-gray-7 dark:bg-surface-gray-8"
      >
        <!-- Search & Filter Toolbar -->
        <div
          class="contacts-view-controls border-b border-slate-200/80 bg-[#f4f7fb] dark:border-outline-gray-7 dark:bg-surface-gray-9"
        >
          <ViewControls
            :key="activeTab"
            ref="viewControls"
            v-model="contacts"
            v-model:loadMore="loadMore"
            v-model:resizeColumn="triggerResize"
            v-model:updatedPageCount="updatedPageCount"
            :filters="activeTabFilters"
            :options="{
              hideColumnsButton: true,
            }"
            doctype="Contact"
          />
        </div>

        <!-- Contacts Table -->
        <ContactsListView
          v-if="contacts.data && rows.length"
          :key="activeTab"
          ref="contactsListView"
          v-model="contacts.data.page_length_count"
          v-model:list="contacts"
          :currentTab="activeTab"
          :rows="rows"
          :columns="columns"
          :options="{
            showTooltip: false,
            resizeColumn: true,
            rowCount: contacts.data.row_count,
            totalCount: contacts.data.total_count,
          }"
          @reload="onListReload"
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

        <!-- Empty State -->
        <EmptyState
          v-else-if="contacts.data && !rows.length"
          name="Contacts"
          :icon="ContactsIcon"
          :title="__('No contacts yet')"
          :description="
            __(
              'Contacts are the people you talk to at your leads and customers. They are added when you convert a lead, or you can add them here.',
            )
          "
          :filtered="!!Object.keys(contacts.params?.filters || {}).length"
          docsLink="https://docs.frappe.io/crm/contact"
          importDoctype="Contact"
          @create="showContactModal = true"
        />
      </div>
    </div>

    <ContactModal
      v-if="showContactModal"
      v-model="showContactModal"
      :contact="{}"
    />
  </div>
</template>

<script setup>
import CustomActions from '@/components/CustomActions.vue'
import ContactsIcon from '@/components/Icons/ContactsIcon.vue'
import ContactModal from '@/components/Modals/ContactModal.vue'
import ContactsListView from '@/components/ListViews/ContactsListView.vue'
import EmptyState from '@/components/ListViews/EmptyState.vue'
import ViewControls from '@/components/ViewControls.vue'
import LucidePlus from '~icons/lucide/plus'
import LucideUsers from '~icons/lucide/users'
import LucideUser from '~icons/lucide/user'
import LucideTrash2 from '~icons/lucide/trash-2'
import { getMeta } from '@/stores/meta'
import { organizationsStore } from '@/stores/organizations.js'
import { sessionStore } from '@/stores/session'
import { usersStore } from '@/stores/users'
import { globalStore } from '@/stores/global'
import { formatDate, timeAgo } from '@/utils'
import { timestampCell } from '@/composables/useTimelinePreferences'
import { call, createResource } from 'frappe-ui'
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const { $socket } = globalStore()

const { getFormattedPercent, getFormattedFloat, getFormattedCurrency } =
  getMeta('Contact')
const { getOrganization } = organizationsStore()
const { user: currentSessionUser } = sessionStore()
const { getUser, isAdmin: checkIsAdmin } = usersStore()

const route = useRoute()
const router = useRouter()

const showContactModal = ref(false)
const contactsListView = ref(null)

// contacts data is loaded in the ViewControls component
const contacts = ref({})
const loadMore = ref(1)
const triggerResize = ref(1)
const updatedPageCount = ref(20)
const viewControls = ref(null)

// 1. User role & permissions
const isAdmin = computed(() => {
  if (currentSessionUser === 'Administrator') return true
  const u = getUser(currentSessionUser)
  return (
    u?.role === 'System Manager' ||
    u?.role === 'Sales Manager' ||
    checkIsAdmin(currentSessionUser)
  )
})

// 2. Active Tab (default: unassigned)
const activeTab = ref(
  ['unassigned', 'assigned', 'dropped'].includes(route.query.tab)
    ? route.query.tab
    : 'unassigned',
)

watch(
  () => route.query.tab,
  (tab) => {
    if (
      tab &&
      ['unassigned', 'assigned', 'dropped'].includes(tab) &&
      activeTab.value !== tab
    ) {
      activeTab.value = tab
      fetchTabCounts()
    }
  },
)

// 3. Dynamic Counts for the tabs
const tabCounts = ref({
  unassigned: 0,
  assigned: 0,
  dropped: 0,
})

const tabCountsResource = createResource({
  url: 'crm.api.contact.get_contact_tab_counts',
  auto: true,
  onSuccess: (data) => {
    if (data) {
      tabCounts.value = {
        unassigned: data.unassigned ?? 0,
        assigned: data.assigned ?? 0,
        dropped: data.dropped ?? 0,
      }
    }
  },
})

function fetchTabCounts() {
  tabCountsResource.reload()
}

function onListReload() {
  fetchTabCounts()
  viewControls.value?.reload?.()
}

let realtimeReloadTimer = null
function onContactsRealtimeUpdate() {
  clearTimeout(realtimeReloadTimer)
  realtimeReloadTimer = setTimeout(() => {
    fetchTabCounts()
    viewControls.value?.reload?.()
  }, 300)
}

onMounted(() => {
  fetchTabCounts()
  if ($socket) {
    $socket.on('crm_tasks_updated', onContactsRealtimeUpdate)
  }
})

onBeforeUnmount(() => {
  clearTimeout(realtimeReloadTimer)
  if ($socket) {
    $socket.off('crm_tasks_updated', onContactsRealtimeUpdate)
  }
})

const tabs = computed(() => [
  {
    label: __('Unassigned'),
    value: 'unassigned',
    count: tabCounts.value.unassigned,
  },
  {
    label: __('Assigned'),
    value: 'assigned',
    count: tabCounts.value.assigned,
  },
  {
    label: __('Dropped'),
    value: 'dropped',
    count: tabCounts.value.dropped,
  },
])

function tabIcon(value) {
  if (value === 'assigned') return LucideUsers
  if (value === 'dropped') return LucideTrash2
  return LucideUser
}

function setTab(tab) {
  if (activeTab.value === tab) return
  activeTab.value = tab
  router.replace({ query: { ...route.query, tab } })
  fetchTabCounts()
  nextTick(() => {
    viewControls.value?.reload?.()
  })
}

// 4. Mutually exclusive active tab filters
const activeTabFilters = computed(() => {
  if (activeTab.value === 'assigned') {
    if (isAdmin.value) {
      return {
        _assign: ['is', 'set'],
        custom_is_dropped: 0,
      }
    } else {
      return {
        _assign: ['like', `%${currentSessionUser}%`],
        custom_is_dropped: 0,
      }
    }
  } else if (activeTab.value === 'dropped') {
    return {
      custom_is_dropped: 1,
    }
  } else {
    // Unassigned (default)
    return {
      _assign: ['is', 'not set'],
      custom_is_dropped: 0,
    }
  }
})

const rows = computed(() => {
  if (
    !contacts.value?.data?.data ||
    !['list', 'group_by'].includes(contacts.value.data.view_type)
  )
    return []
  return contacts.value?.data.data.map((contact) => {
    let _rows = {
      name: contact.name,
      _liked_by: contact._liked_by,
      _assign: contact._assign,
      custom_is_dropped: contact.custom_is_dropped,
    }

    // 1. Name + Organization layout
    _rows.full_name = {
      label: contact.full_name || '—',
      image_label: contact.full_name,
      image: contact.image,
      company_name: contact.company_name || '',
    }

    // 2. Designation
    _rows.designation = contact.designation || '—'

    // 3. Email
    _rows.email_id = contact.email_id || '—'

    // 4. Phone
    _rows.mobile_no = contact.mobile_no || contact.phone || '—'

    // 5. Country
    const countryVal = contact.custom_country || contact.country
    _rows.custom_country =
      countryVal && countryVal !== 'Not Available' ? countryVal : '—'

    // 6. Timezone
    const tzVal = contact.custom_timezone || contact.timezone
    _rows.custom_timezone = tzVal && tzVal !== 'Not Available' ? tzVal : '—'

    // 7. Data Age
    _rows.data_age = contact.creation ? timestampCell(contact.creation) : '—'

    // 8. Last Updated on
    _rows.modified = contact.modified ? timestampCell(contact.modified) : '—'

    return _rows
  })
})

const columns = computed(() => {
  return [
    {
      label: __('Name'),
      type: 'Data',
      key: 'full_name',
      width: '18rem',
    },
    {
      label: __('Email'),
      type: 'Data',
      key: 'email_id',
      width: '15rem',
    },
    {
      label: __('Phone'),
      type: 'Data',
      key: 'mobile_no',
      width: '12rem',
    },
    {
      label: __('Country'),
      type: 'Data',
      key: 'custom_country',
      width: '10rem',
    },
    {
      label: __('Timezone'),
      type: 'Data',
      key: 'custom_timezone',
      width: '12rem',
    },
    {
      label: __('Data Age'),
      type: 'Data',
      key: 'data_age',
      width: '10rem',
    },
    {
      label: __('Last Updated on'),
      type: 'Datetime',
      key: 'modified',
      width: '12rem',
      align: 'right',
    },
  ]
})
</script>

<style scoped>
.contacts-view-controls :deep(> div) {
  padding-top: 0.625rem;
  padding-bottom: 0.625rem;
  padding-left: 1rem;
  padding-right: 1rem;
}

.contacts-view-controls :deep(input),
.contacts-view-controls :deep(button) {
  border-radius: 0.5rem;
  min-height: 2rem;
}

.contacts-view-controls :deep(button) {
  background-color: #ffffff;
  border: 1px solid rgba(203, 213, 225, 0.8);
}

.contacts-view-controls :deep(button:hover) {
  background-color: #f8fafc;
}

.contacts-view-controls :deep(input) {
  background-color: #eef2f7;
  border: 1px solid transparent;
}

.contacts-view-controls :deep(input:focus) {
  background-color: #ffffff;
  border-color: #cbd5e1;
}

:global(.dark) .contacts-view-controls :deep(button) {
  background-color: var(--surface-gray-8, #1e293b);
  border-color: var(--outline-gray-7, #334155);
}

:global(.dark) .contacts-view-controls :deep(input) {
  background-color: var(--surface-gray-8, #1e293b);
}
</style>
