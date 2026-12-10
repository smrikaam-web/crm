<template>
  <aside
    class="w-full shrink-0 border-t border-gray-200 bg-white dark:border-surface-gray-7 dark:bg-surface-gray-8 xl:w-[320px] xl:border-l xl:border-t-0"
  >
    <!-- Panel Header -->
    <div
      class="flex items-center justify-between border-b border-gray-100 px-5 py-4 dark:border-surface-gray-7"
    >
      <div class="flex items-center gap-2">
        <svg
          class="size-4.5 text-gray-700 dark:text-ink-white"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
        >
          <circle cx="12" cy="12" r="3" />
          <path
            d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"
          />
        </svg>
        <h2 class="text-sm font-bold text-gray-900 dark:text-ink-white">
          {{ __('Booking Hub Settings') }}
        </h2>
      </div>
      <button
        type="button"
        class="rounded-lg p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600 xl:hidden"
        @click="$emit('close')"
      >
        ×
      </button>
    </div>

    <div class="divide-y divide-gray-100 dark:divide-surface-gray-7">
      <!-- 1. Website Sources -->
      <div class="p-4">
        <div class="mb-3 flex items-start gap-2.5">
          <span class="mt-0.5 text-gray-500">
            <svg
              class="size-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <circle cx="12" cy="12" r="10" />
              <line x1="2" y1="12" x2="22" y2="12" />
              <path
                d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"
              />
            </svg>
          </span>
          <div class="flex-1">
            <div class="text-xs font-bold text-gray-900 dark:text-ink-white">
              {{ __('Website Sources') }}
            </div>
            <div class="text-[11px] text-gray-500 dark:text-ink-gray-4">
              {{ __('Enable or disable booking sources.') }}
            </div>
          </div>
        </div>

        <div class="space-y-2.5">
          <div
            v-for="src in allSources"
            :key="src.source_id"
            class="flex items-center justify-between gap-2"
          >
            <div class="flex min-w-0 items-center gap-2">
              <div
                class="flex size-6 shrink-0 items-center justify-center rounded-md text-[11px] font-black"
                :class="getSourceLogoConfig(src).bgClass"
              >
                {{ getSourceLogoConfig(src).letter }}
              </div>
              <div class="min-w-0 text-xs">
                <div
                  class="truncate font-semibold text-gray-800 dark:text-ink-white"
                >
                  {{ src.source_name }}
                </div>
                <div class="truncate text-[10px] text-gray-400">
                  ({{ src.domain }})
                </div>
              </div>
            </div>

            <button
              type="button"
              role="switch"
              :aria-checked="Boolean(src.is_active)"
              :disabled="!canManage"
              class="relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 disabled:cursor-not-allowed disabled:opacity-50"
              :class="src.is_active ? 'bg-purple-600' : 'bg-gray-200'"
              @click="$emit('toggle-source', src)"
            >
              <span
                class="pointer-events-none inline-block size-4 transform rounded-full bg-white shadow transition duration-200"
                :class="src.is_active ? 'translate-x-4' : 'translate-x-0'"
              />
            </button>
          </div>
        </div>

        <div
          v-if="canManage"
          class="mt-3 flex items-center justify-between border-t border-gray-100 pt-2.5 text-[11px] dark:border-surface-gray-7"
        >
          <button
            type="button"
            class="font-semibold text-purple-600 hover:text-purple-700"
            @click="$emit('add-source')"
          >
            + {{ __('Add Source') }}
          </button>
          <router-link
            to="/booking-hub/manage-sources"
            class="font-medium text-gray-500 hover:text-gray-800 dark:text-ink-gray-4"
          >
            {{ __('Manage Sources') }}
          </router-link>
        </div>
      </div>

      <!-- 2. Booking Permissions (Administrator Only) -->
      <div class="p-4">
        <div class="mb-3 flex items-start gap-2.5">
          <span class="mt-0.5 text-gray-500">
            <svg
              class="size-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
              <path d="M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
          </span>
          <div>
            <div class="text-xs font-bold text-gray-900 dark:text-ink-white">
              {{ __('Booking Permissions') }}
            </div>
            <div class="text-[11px] text-gray-500 dark:text-ink-gray-4">
              {{ __('Enforced on Booking Hub APIs (Administrator editable).') }}
            </div>
          </div>
        </div>

        <div class="space-y-2.5 text-xs">
          <div class="flex items-center justify-between gap-2">
            <span class="text-gray-600 dark:text-ink-gray-3">{{
              __('View Bookings')
            }}</span>
            <select
              :value="settings.view_bookings"
              :disabled="!canAdmin"
              class="w-36 rounded-lg border border-gray-200 bg-white px-2 py-1 text-[11px] font-medium text-gray-700 focus:border-purple-500 focus:outline-none disabled:opacity-60 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
              @change="onSettingChange('view_bookings', $event.target.value)"
            >
              <option value="All CRM Users">{{ __('All CRM Users') }}</option>
              <option value="Manager & Administrator">
                {{ __('Manager & Administrator') }}
              </option>
              <option value="Administrator Only">
                {{ __('Administrator Only') }}
              </option>
            </select>
          </div>
          <div class="flex items-center justify-between gap-2">
            <span class="text-gray-600 dark:text-ink-gray-3">{{
              __('Manage Bookings')
            }}</span>
            <select
              :value="settings.manage_bookings"
              :disabled="!canAdmin"
              class="w-36 rounded-lg border border-gray-200 bg-white px-2 py-1 text-[11px] font-medium text-gray-700 focus:border-purple-500 focus:outline-none disabled:opacity-60 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
              @change="onSettingChange('manage_bookings', $event.target.value)"
            >
              <option value="Manager & Administrator">
                {{ __('Manager & Administrator') }}
              </option>
              <option value="Administrator Only">
                {{ __('Administrator Only') }}
              </option>
              <option value="All CRM Users">{{ __('All CRM Users') }}</option>
            </select>
          </div>
          <div class="flex items-center justify-between gap-2">
            <span class="text-gray-600 dark:text-ink-gray-3">{{
              __('Delete Bookings')
            }}</span>
            <select
              :value="settings.delete_bookings"
              :disabled="!canAdmin"
              class="w-36 rounded-lg border border-gray-200 bg-white px-2 py-1 text-[11px] font-medium text-gray-700 focus:border-purple-500 focus:outline-none disabled:opacity-60 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
              @change="onSettingChange('delete_bookings', $event.target.value)"
            >
              <option value="Administrator Only">
                {{ __('Administrator Only') }}
              </option>
              <option value="Manager & Administrator">
                {{ __('Manager & Administrator') }}
              </option>
            </select>
          </div>
        </div>
      </div>

      <!-- 3. Booking Preferences -->
      <div class="p-4">
        <div class="mb-3 flex items-start gap-2.5">
          <span class="mt-0.5 text-gray-500">
            <svg
              class="size-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
              <line x1="16" y1="2" x2="16" y2="6" />
              <line x1="8" y1="2" x2="8" y2="6" />
              <line x1="3" y1="10" x2="21" y2="10" />
            </svg>
          </span>
          <div>
            <div class="text-xs font-bold text-gray-900 dark:text-ink-white">
              {{ __('Booking Preferences') }}
            </div>
            <div class="text-[11px] text-gray-500 dark:text-ink-gray-4">
              {{ __('Calendar timezone and date display format.') }}
            </div>
          </div>
        </div>

        <div class="space-y-2.5 text-xs">
          <div class="flex items-center justify-between gap-2">
            <span class="text-gray-600 dark:text-ink-gray-3">{{
              __('Timezone')
            }}</span>
            <select
              :value="settings.timezone"
              :disabled="!canManage"
              class="w-36 rounded-lg border border-gray-200 bg-white px-2 py-1 text-[11px] font-medium text-gray-700 focus:border-purple-500 focus:outline-none disabled:opacity-60 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
              @change="onSettingChange('timezone', $event.target.value)"
            >
              <option value="Asia/Kolkata">Asia/Kolkata (GMT+05:30)</option>
              <option value="UTC">UTC (GMT+00:00)</option>
              <option value="America/New_York">America/New_York</option>
              <option value="Europe/London">Europe/London</option>
            </select>
          </div>
          <div class="flex items-center justify-between gap-2">
            <span class="text-gray-600 dark:text-ink-gray-3">{{
              __('Date Format')
            }}</span>
            <select
              :value="settings.date_format"
              :disabled="!canManage"
              class="w-36 rounded-lg border border-gray-200 bg-white px-2 py-1 text-[11px] font-medium text-gray-700 focus:border-purple-500 focus:outline-none disabled:opacity-60 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
              @change="onSettingChange('date_format', $event.target.value)"
            >
              <option value="MMM DD, YYYY">Dec 31, 2026 (MMM DD, YYYY)</option>
              <option value="YYYY-MM-DD">2026-12-31 (YYYY-MM-DD)</option>
              <option value="DD/MM/YYYY">31/12/2026 (DD/MM/YYYY)</option>
            </select>
          </div>
        </div>
      </div>

      <!-- 4. Data & Deletion Behavior -->
      <div class="p-4">
        <div class="mb-3 flex items-start gap-2.5">
          <span class="mt-0.5 text-gray-500">
            <svg
              class="size-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
            >
              <ellipse cx="12" cy="5" rx="9" ry="3" />
              <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3" />
              <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
            </svg>
          </span>
          <div>
            <div class="text-xs font-bold text-gray-900 dark:text-ink-white">
              {{ __('Data & Deletion') }}
            </div>
            <div class="text-[11px] text-gray-500 dark:text-ink-gray-4">
              {{
                __(
                  'Soft Delete marks bookings Cancelled; Permanent Delete removes records.',
                )
              }}
            </div>
          </div>
        </div>

        <div class="space-y-2.5 text-xs">
          <div class="flex items-center justify-between gap-2">
            <span class="text-gray-600 dark:text-ink-gray-3">{{
              __('Delete Behavior')
            }}</span>
            <select
              :value="settings.delete_behavior"
              :disabled="!canAdmin"
              class="w-36 rounded-lg border border-gray-200 bg-white px-2 py-1 text-[11px] font-medium text-gray-700 focus:border-purple-500 focus:outline-none disabled:opacity-60 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
              @change="onSettingChange('delete_behavior', $event.target.value)"
            >
              <option value="Soft Delete">Soft Delete (Recommended)</option>
              <option value="Permanent Delete">Permanent Delete</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { getSourceLogoConfig } from '@/utils/bookingHub'

defineProps({
  allSources: { type: Array, default: () => [] },
  settings: { type: Object, required: true },
  canManage: { type: Boolean, default: false },
  canAdmin: { type: Boolean, default: false },
})

const emit = defineEmits([
  'update-setting',
  'toggle-source',
  'add-source',
  'close',
])

function onSettingChange(key, value) {
  emit('update-setting', { key, value })
}
</script>
