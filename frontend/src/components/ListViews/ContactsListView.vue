<template>
  <ListView
    :class="$attrs.class"
    :columns="columns"
    :rows="rows"
    :options="{
      getRowRoute: (row) => ({
        name: 'Contact',
        params: { contactId: row.name },
        query: { view: route.query.view, viewType: route.params.viewType },
      }),
      selectable: options.selectable,
      showTooltip: options.showTooltip,
      resizeColumn: options.resizeColumn,
    }"
    row-key="name"
    @update:selections="(selections) => emit('selectionsChanged', selections)"
  >
    <ListHeader
      class="border-b border-slate-200/80 bg-white px-4 py-1 text-[12px] font-medium text-[#475569] dark:border-outline-gray-7 dark:bg-surface-gray-9 dark:text-ink-gray-4"
      @columnWidthUpdated="emit('columnWidthUpdated')"
    >
      <ListHeaderItem
        v-for="column in columns"
        :key="column.key"
        :item="column"
        @columnWidthUpdated="(e) => onColumnWidthUpdated(e, column)"
      >
        <Button
          v-if="column.key == '_liked_by'"
          variant="ghost"
          class="!h-4"
          @click="() => emit('applyLikeFilter')"
        >
          <HeartIcon
            class="h-4 w-4"
            :class="isLikeFilterApplied ? 'fill-red-500 text-red-500' : ''"
          />
        </Button>
      </ListHeaderItem>
    </ListHeader>
    <ListRows
      v-slot="{ column, item, row }"
      class="contacts-list-rows px-2 sm:px-3 divide-y divide-slate-100 dark:divide-outline-gray-7"
      :rows="rows"
      doctype="Contact"
    >
      <ListRowItem :item="item" :align="column.align" class="overflow-hidden">
        <template #prefix>
          <div
            v-if="column.key === '_assign'"
            class="flex items-center gap-1.5 truncate"
          >
            <MultipleAvatar
              v-if="Array.isArray(item) && item.length"
              :avatars="item"
              size="sm"
            />
            <span
              v-if="Array.isArray(item) && item.length"
              class="truncate text-sm font-medium text-ink-gray-9 dark:text-ink-white"
            >
              {{ item.map((a) => a.label || a.name).join(', ') }}
            </span>
          </div>
          <div v-else-if="column.key === 'full_name'">
            <Avatar
              v-if="item.label"
              class="flex items-center ring-1 ring-slate-200/70 dark:ring-outline-gray-7"
              :image="item.image"
              :label="item.image_label"
              size="sm"
            />
          </div>
          <div v-else-if="column.key === 'company_name'">
            <Avatar
              v-if="item.label"
              class="flex items-center ring-1 ring-slate-200/70 dark:ring-outline-gray-7"
              :image="item.logo"
              :label="item.label"
              size="sm"
            />
          </div>
          <div v-else-if="column.key === 'mobile_no' && item">
            <PhoneIcon class="h-3.5 w-3.5 text-[#64748b] dark:text-ink-gray-4" />
          </div>
        </template>
        <template #default="{ label }">
          <div
            v-if="
              ['modified', 'creation', 'data_age'].includes(column.key) &&
              item &&
              item.timeAgo
            "
            class="truncate text-[13px] text-[#475569] dark:text-ink-gray-3"
          >
            <Tooltip :text="item.label">
              <div>{{ item.timeAgo }}</div>
            </Tooltip>
          </div>
          <div v-else-if="column.type === 'Check'">
            <FormControl
              type="checkbox"
              :modelValue="item"
              :disabled="true"
              class="text-ink-gray-9"
            />
          </div>
          <div v-else-if="column.key === '_liked_by'">
            <Button
              variant="ghost"
              @click.stop.prevent="
                () => emit('likeDoc', { name: row.name, liked: isLiked(item) })
              "
            >
              <HeartIcon
                class="h-4 w-4"
                :class="isLiked(item) ? 'fill-red-500 text-red-500' : ''"
              />
            </Button>
          </div>
          <RatingInput
            v-else-if="column.type === 'Rating'"
            :value="item"
            class="!opacity-100 flex-nowrap overflow-auto"
            :disabled="true"
            :max="column.options || 5"
          />
          <!-- Name + Organization underneath -->
          <div
            v-else-if="column.key === 'full_name'"
            class="flex flex-col min-w-0 py-0.5"
          >
            <span
              class="truncate text-[13px] font-semibold text-[#102a50] dark:text-ink-white"
            >
              {{ item?.label || '—' }}
            </span>
            <span
              v-if="item?.company_name"
              class="truncate text-[11px] text-[#64748b] dark:text-ink-gray-4"
            >
              {{ item.company_name }}
            </span>
          </div>
          <div
            v-else-if="label || (typeof item === 'string' && item)"
            class="truncate text-[13px] text-[#334155] dark:text-ink-gray-2"
          >
            {{ getLabel(label || item, column) }}
          </div>
          <div v-else class="text-ink-gray-4">—</div>
        </template>
      </ListRowItem>
    </ListRows>
    <ListSelectBanner>
      <template #actions="{ selections, unselectAll }">
        <Dropdown
          :options="listBulkActionsRef.bulkActions(selections, unselectAll)"
        >
          <Button icon="lucide-more-horizontal" variant="ghost" />
        </Dropdown>
      </template>
    </ListSelectBanner>
  </ListView>
  <ListFooter
    v-if="pageLengthCount"
    v-model="pageLengthCount"
    class="border-t border-slate-200/80 bg-white px-5 py-3 dark:border-outline-gray-7 dark:bg-surface-gray-9"
    :options="{
      rowCount: options.rowCount,
      totalCount: options.totalCount,
    }"
    @loadMore="emit('loadMore')"
  />
  <ListBulkActions
    ref="listBulkActionsRef"
    v-model="list"
    doctype="Contact"
    :currentTab="currentTab"
    @reload="emit('reload', $event)"
  />
</template>
<script setup>
import MultipleAvatar from '@/components/MultipleAvatar.vue'
import HeartIcon from '@/components/Icons/HeartIcon.vue'
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import RatingInput from '@/components/Controls/RatingInput.vue'
import ListBulkActions from '@/components/ListBulkActions.vue'
import ListRows from '@/components/ListViews/ListRows.vue'
import { isTranslatable, formatDuration } from '@/utils'
import { Avatar, Tooltip, Dropdown } from 'frappe-ui'
import {
  ListView,
  ListHeader,
  ListHeaderItem,
  ListSelectBanner,
  ListRowItem,
  ListFooter,
} from 'frappe-ui/experimental'
import { sessionStore } from '@/stores/session'
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'

defineProps({
  rows: { type: Array, required: true },
  columns: { type: Array, required: true },
  currentTab: { type: String, default: 'unassigned' },
  options: {
    type: Object,
    default: () => ({
      selectable: true,
      showTooltip: true,
      resizeColumn: false,
      totalCount: 0,
      rowCount: 0,
    }),
  },
})

const emit = defineEmits([
  'loadMore',
  'updatePageCount',
  'columnWidthUpdated',
  'applyFilter',
  'applyLikeFilter',
  'likeDoc',
  'selectionsChanged',
  'reload',
])

const route = useRoute()

const pageLengthCount = defineModel({ type: Number })
const list = defineModel('list', { type: Object })

function onColumnWidthUpdated({ width, save }, column) {
  column.width = width
  if (save) emit('columnWidthUpdated', column)
}

function getLabel(label, column) {
  if (!label || label === '' || label === '—') return '—'
  if (column.type === 'Duration') return formatDuration(label)
  if (column.options && isTranslatable(column.options)) return __(label)
  return label
}

const isLikeFilterApplied = computed(() => {
  return list.value.params?.filters?._liked_by ? true : false
})

const { user } = sessionStore()

function isLiked(item) {
  if (item) {
    let likedByMe = JSON.parse(item)
    return likedByMe.includes(user)
  }
}

watch(pageLengthCount, (val, old_value) => {
  if (val === old_value) return
  emit('updatePageCount', val)
})

const listBulkActionsRef = ref(null)

defineExpose({
  customListActions: computed(
    () => listBulkActionsRef.value?.customListActions,
  ),
})
</script>

<style scoped>
.contacts-list-rows :deep(> div) {
  transition: background-color 150ms ease;
}

.contacts-list-rows :deep(> div:hover) {
  background-color: rgba(241, 245, 249, 0.7);
}

.contacts-list-rows :deep(.avatar > div) {
  background-color: #e8f0fe;
  color: #1e3a8a;
  font-weight: 600;
}

:global(.dark) .contacts-list-rows :deep(> div:hover) {
  background-color: rgba(30, 41, 59, 0.5);
}
</style>
