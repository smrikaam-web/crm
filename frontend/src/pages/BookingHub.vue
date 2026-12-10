<template>
  <div
    class="flex h-full flex-col overflow-y-auto bg-surface-white dark:bg-surface-gray-9 xl:flex-row xl:overflow-hidden"
  >
    <!-- Main Left/Center Workspace -->
    <div class="flex-1 min-w-0 overflow-y-auto">
      <div class="space-y-5 p-6">
        <!-- 1. Top Header -->
        <header class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1
              class="text-2xl font-bold tracking-tight text-gray-900 dark:text-ink-white"
            >
              {{ __('Booking Hub') }}
            </h1>
            <p class="mt-0.5 text-xs text-gray-500 dark:text-ink-gray-4">
              {{
                __(
                  'Manage and track all website bookings and enquiries in one place.',
                )
              }}
            </p>
          </div>

          <div class="flex items-center gap-2.5">
            <!-- View Calendar Button -->
            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-xl border border-gray-200 bg-white px-3.5 py-2 text-xs font-semibold text-gray-700 shadow-sm transition hover:bg-gray-50 dark:border-surface-gray-7 dark:bg-surface-gray-8 dark:text-ink-white"
              :class="{
                'border-purple-300 bg-purple-50 text-purple-700':
                  showCalendarView,
              }"
              @click="showCalendarView = !showCalendarView"
            >
              <svg
                class="size-4 text-gray-500"
                :class="{ 'text-purple-600': showCalendarView }"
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
              <span>{{
                showCalendarView ? __('Back to Bookings') : __('View Calendar')
              }}</span>
            </button>

            <!-- Settings Button -->
            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-purple-700"
              @click="showSettingsPanel = !showSettingsPanel"
            >
              <svg
                class="size-4"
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
              <span>{{ __('Settings') }}</span>
            </button>
          </div>
        </header>

        <!-- Calendar View (when View Calendar is clicked) -->
        <BookingHubCalendarView
          v-if="showCalendarView"
          :selected-date="selectedDateFilter"
          :source-id="selectedSourceFilter"
          :timezone="hubSettings.timezone"
          :refresh-key="calendarRefreshKey"
          @back="showCalendarView = false"
          @select-date="onCalendarDateSelected"
        />

        <!-- Default Booking Hub Workspace -->
        <template v-else>
          <!-- 2. Summary Metric Cards (4 Cards) -->
          <div class="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
            <!-- Total Bookings -->
            <div
              class="flex items-center gap-3.5 rounded-2xl border border-gray-100 bg-white p-4 shadow-sm dark:border-surface-gray-7 dark:bg-surface-gray-8"
            >
              <div
                class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-purple-50 text-purple-600 dark:bg-purple-950 dark:text-purple-400"
              >
                <svg
                  class="size-5"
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
              </div>
              <div>
                <div
                  class="text-xs font-medium text-gray-500 dark:text-ink-gray-4"
                >
                  {{ __('Total Bookings') }}
                </div>
                <div
                  class="text-2xl font-bold text-gray-900 dark:text-ink-white"
                >
                  {{ metrics.total_bookings }}
                </div>
              </div>
            </div>

            <!-- New Bookings -->
            <div
              class="flex items-center gap-3.5 rounded-2xl border border-purple-100 bg-purple-50/40 p-4 shadow-sm dark:border-surface-gray-7 dark:bg-surface-gray-8"
            >
              <div
                class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-purple-100 text-purple-600 dark:bg-purple-950 dark:text-purple-400"
              >
                <svg
                  class="size-5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <path
                    d="M12 3l1.9 4.5L18.5 9l-4.6 1.5L12 15l-1.9-4.5L5.5 9l4.6-1.5L12 3z"
                  />
                </svg>
              </div>
              <div>
                <div
                  class="text-xs font-medium text-gray-500 dark:text-ink-gray-4"
                >
                  {{ __('New Bookings') }}
                </div>
                <div
                  class="text-2xl font-bold text-gray-900 dark:text-ink-white"
                >
                  {{ metrics.new_bookings }}
                </div>
              </div>
            </div>

            <!-- Confirmed -->
            <div
              class="flex items-center gap-3.5 rounded-2xl border border-gray-100 bg-white p-4 shadow-sm dark:border-surface-gray-7 dark:bg-surface-gray-8"
            >
              <div
                class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-green-50 text-green-600 dark:bg-green-950 dark:text-green-400"
              >
                <svg
                  class="size-5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <circle cx="12" cy="12" r="9" />
                  <polyline points="9 12 11 14 15 10" />
                </svg>
              </div>
              <div>
                <div
                  class="text-xs font-medium text-gray-500 dark:text-ink-gray-4"
                >
                  {{ __('Confirmed') }}
                </div>
                <div
                  class="text-2xl font-bold text-gray-900 dark:text-ink-white"
                >
                  {{ metrics.confirmed_appointments }}
                </div>
              </div>
            </div>

            <!-- Cancelled -->
            <div
              class="flex items-center gap-3.5 rounded-2xl border border-gray-100 bg-white p-4 shadow-sm dark:border-surface-gray-7 dark:bg-surface-gray-8"
            >
              <div
                class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-rose-50 text-rose-500 dark:bg-rose-950 dark:text-rose-400"
              >
                <svg
                  class="size-5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                >
                  <circle cx="12" cy="12" r="9" />
                  <line x1="15" y1="9" x2="9" y2="15" />
                  <line x1="9" y1="9" x2="15" y2="15" />
                </svg>
              </div>
              <div>
                <div
                  class="text-xs font-medium text-gray-500 dark:text-ink-gray-4"
                >
                  {{ __('Cancelled') }}
                </div>
                <div
                  class="text-2xl font-bold text-gray-900 dark:text-ink-white"
                >
                  {{ metrics.cancelled_appointments }}
                </div>
              </div>
            </div>
          </div>

          <!-- 3. Website Sources Section (4 Cards in a row on desktop) -->
          <div>
            <div class="mb-3">
              <h2 class="text-sm font-bold text-gray-900 dark:text-ink-white">
                {{ __('Website Sources') }}
              </h2>
              <p class="text-xs text-gray-500 dark:text-ink-gray-4">
                {{ __('Manage and view appointment bookings from your websites.') }}
              </p>
            </div>

            <div
              class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4"
            >
              <div
                v-for="s in sources"
                :key="s.source_id"
                class="group cursor-pointer rounded-2xl border border-gray-100 bg-white p-4 shadow-sm transition hover:border-gray-200 hover:shadow-md dark:border-surface-gray-7 dark:bg-surface-gray-8"
                @click="navigateToSource(s.source_id)"
              >
                <div class="flex items-start justify-between gap-2">
                  <div class="flex min-w-0 items-center gap-2.5">
                    <div
                      class="flex size-9 shrink-0 items-center justify-center rounded-xl shadow-sm"
                      :class="getSourceLogoConfig(s).bgClass"
                    >
                      <span class="text-base font-black tracking-tighter">{{
                        getSourceLogoConfig(s).letter
                      }}</span>
                    </div>
                    <div class="min-w-0">
                      <h3
                        class="truncate text-xs font-bold text-gray-900 dark:text-ink-white"
                      >
                        {{ s.source_name }}
                      </h3>
                      <p
                        class="truncate text-[11px] text-gray-500 dark:text-ink-gray-4"
                      >
                        @{{ s.domain }}
                      </p>
                    </div>
                  </div>

                  <span
                    class="inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                    :class="statusBadgeClass(s.connection_status)"
                  >
                    {{ s.connection_status }}
                  </span>
                </div>

                <div
                  class="mt-4 flex items-center justify-between border-t border-gray-50 pt-3 dark:border-surface-gray-7/60"
                >
                  <div class="flex items-center gap-4 text-xs">
                    <div>
                      <span class="text-gray-400">{{ __('Total') }} </span>
                      <span class="font-bold text-gray-900 dark:text-ink-white">
                        {{ s.total_bookings || 0 }}
                      </span>
                    </div>
                    <div>
                      <span class="text-gray-400">{{ __('New') }} </span>
                      <span class="font-bold text-gray-900 dark:text-ink-white">
                        {{ s.new_bookings || 0 }}
                      </span>
                    </div>
                  </div>

                  <span
                    class="text-gray-400 transition group-hover:translate-x-0.5 group-hover:text-gray-900 dark:group-hover:text-ink-white"
                  >
                    →
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 4. Recent Bookings Section -->
          <div
            class="rounded-2xl border border-gray-100 bg-white shadow-sm dark:border-surface-gray-7 dark:bg-surface-gray-8"
          >
            <!-- Controls Bar -->
            <div
              class="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 p-4 dark:border-surface-gray-7"
            >
              <div class="flex flex-wrap items-center gap-2.5">
                <h2
                  class="text-sm font-bold text-gray-900 dark:text-ink-white"
                >
                  {{ __('Recent Bookings') }}
                </h2>

                <span
                  v-if="selectedDateFilter"
                  class="inline-flex items-center gap-1.5 rounded-full bg-purple-50 px-2.5 py-1 text-xs font-semibold text-purple-700"
                >
                  <span>{{
                    formatBookingDate(
                      selectedDateFilter,
                      hubSettings.date_format,
                    )
                  }}</span>
                  <button
                    type="button"
                    class="rounded-full px-1 hover:bg-purple-200"
                    title="Clear date filter"
                    @click="clearDateFilter"
                  >
                    ×
                  </button>
                </span>
              </div>

              <div class="flex flex-wrap items-center gap-2">
                <!-- Source Filter Dropdown -->
                <select
                  v-model="selectedSourceFilter"
                  class="rounded-xl border border-gray-200 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 shadow-sm focus:border-purple-500 focus:outline-none dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
                  @change="onFilterChange"
                >
                  <option
                    v-for="opt in sourceFilterOptions"
                    :key="opt.value"
                    :value="opt.value"
                  >
                    {{ __(opt.label) }}
                  </option>
                </select>

                <!-- Search Input -->
                <div class="relative flex items-center">
                  <span class="absolute left-3 text-gray-400">
                    <svg
                      class="size-3.5"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="2"
                    >
                      <circle cx="11" cy="11" r="8" />
                      <line x1="21" y1="21" x2="16.65" y2="16.65" />
                    </svg>
                  </span>
                  <input
                    v-model="searchQuery"
                    type="text"
                    placeholder="Search bookings..."
                    class="w-48 rounded-xl border border-gray-200 bg-white py-1.5 pl-8 pr-3 text-xs text-gray-900 placeholder-gray-400 shadow-sm focus:border-purple-500 focus:outline-none dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
                    @input="onSearch"
                  />
                </div>

                <!-- Export Button -->
                <button
                  type="button"
                  class="inline-flex items-center gap-1.5 rounded-xl border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-700 shadow-sm transition hover:bg-gray-50 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
                  @click="exportCsv"
                >
                  <svg
                    class="size-3.5 text-gray-500"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2"
                  >
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="7 10 12 15 17 10" />
                    <line x1="12" y1="15" x2="12" y2="3" />
                  </svg>
                  <span>{{ __('Export') }}</span>
                </button>
              </div>
            </div>

            <!-- Bulk Selection Action Bar -->
            <div
              v-if="selectedBookingIds.length"
              class="flex flex-wrap items-center gap-3 border-b border-gray-100 bg-gray-50/70 px-4 py-2.5 dark:border-surface-gray-7 dark:bg-surface-gray-9/60"
            >
              <span
                class="text-xs font-semibold text-gray-700 dark:text-ink-white"
              >
                {{ selectedBookingIds.length }} {{ __('selected') }}
              </span>

              <div class="relative" v-if="canManageBookings">
                <select
                  v-model="bulkStatusChoice"
                  class="rounded-lg border border-purple-200 bg-purple-50 px-2.5 py-1 text-xs font-semibold text-purple-700 focus:outline-none"
                  @change="applyBulkStatus"
                >
                  <option value="" disabled>{{ __('Change status') }}</option>
                  <option
                    v-for="st in [
                      'New',
                      'Confirmed',
                      'Upcoming',
                      'Completed',
                      'Cancelled',
                      'Rescheduled',
                    ]"
                    :key="st"
                    :value="st"
                  >
                    {{ st }}
                  </option>
                </select>
              </div>

              <button
                v-if="canDeleteBookings"
                type="button"
                class="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-600 transition hover:bg-rose-100"
                @click="promptDeleteBookings(selectedBookingIds)"
              >
                <span>{{ __('Delete selected') }}</span>
              </button>
            </div>

            <!-- Data Table -->
            <div class="overflow-x-auto">
              <table class="w-full text-left text-xs">
                <thead
                  class="border-b border-gray-100 bg-gray-50/50 text-[11px] font-semibold text-gray-500 dark:border-surface-gray-7 dark:bg-surface-gray-9"
                >
                  <tr>
                    <th class="py-3 pl-4 pr-2">
                      <input
                        type="checkbox"
                        class="rounded border-gray-300 text-purple-600 focus:ring-purple-500"
                        :checked="allVisibleSelected"
                        @change="toggleSelectAll"
                      />
                    </th>
                    <th class="px-3 py-3">{{ __('Customer Name') }}</th>
                    <th class="px-3 py-3">{{ __('Company') }}</th>
                    <th class="px-3 py-3">{{ __('Email') }}</th>
                    <th class="px-3 py-3">{{ __('Appointment') }}</th>
                    <th class="px-3 py-3">{{ __('Source') }}</th>
                    <th class="px-3 py-3">{{ __('Status') }}</th>
                    <th class="py-3 pl-3 pr-4 text-right">
                      {{ __('Actions') }}
                    </th>
                  </tr>
                </thead>
                <tbody
                  class="divide-y divide-gray-100 dark:divide-surface-gray-7"
                >
                  <tr
                    v-for="b in bookings"
                    :key="b.name"
                    class="transition hover:bg-gray-50/60 dark:hover:bg-surface-gray-7/40"
                    :class="{
                      'bg-purple-50/30': selectedBookingIds.includes(b.name),
                    }"
                  >
                    <td class="py-3 pl-4 pr-2">
                      <input
                        type="checkbox"
                        class="rounded border-gray-300 text-purple-600 focus:ring-purple-500"
                        :checked="selectedBookingIds.includes(b.name)"
                        @change="toggleRowSelection(b.name)"
                      />
                    </td>

                    <td
                      class="px-3 py-3 font-semibold text-gray-900 dark:text-ink-white"
                    >
                      {{ b.customer_name }}
                    </td>

                    <td class="px-3 py-3 text-gray-600 dark:text-ink-gray-3">
                      {{ b.company_name || '—' }}
                    </td>

                    <td class="px-3 py-3 text-gray-600 dark:text-ink-gray-3">
                      {{ b.email }}
                    </td>

                    <td class="px-3 py-3 text-gray-700 dark:text-ink-gray-3">
                      <div class="flex items-center gap-1.5 font-medium">
                        <svg
                          class="size-3.5 shrink-0 text-gray-400"
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          stroke-width="2"
                        >
                          <rect
                            x="3"
                            y="4"
                            width="18"
                            height="18"
                            rx="2"
                            ry="2"
                          />
                          <line x1="16" y1="2" x2="16" y2="6" />
                          <line x1="8" y1="2" x2="8" y2="6" />
                          <line x1="3" y1="10" x2="21" y2="10" />
                        </svg>
                        <span>{{
                          formatBookingDate(
                            b.appointment_date,
                            hubSettings.date_format,
                          )
                        }}</span>
                      </div>
                      <div
                        v-if="b.appointment_time"
                        class="mt-0.5 text-[11px] text-gray-400"
                      >
                        {{ b.appointment_time }}
                      </div>
                    </td>

                    <td class="px-3 py-3">
                      <span
                        class="inline-block rounded-md px-2 py-0.5 text-[11px] font-semibold"
                        :class="sourceBadgeClass(b.source_name || b.source)"
                      >
                        {{ b.source_name || b.source }}
                      </span>
                    </td>

                    <td class="px-3 py-3">
                      <span
                        class="inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
                        :class="bookingStatusBadgeClass(b.booking_status)"
                      >
                        {{ b.booking_status }}
                      </span>
                    </td>

                    <td class="relative py-3 pl-3 pr-4 text-right">
                      <div class="flex items-center justify-end gap-1">
                        <button
                          type="button"
                          title="View details"
                          class="rounded-lg p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700 dark:hover:bg-surface-gray-7"
                          @click="openRowDetail(b)"
                        >
                          <svg
                            class="size-4"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            stroke-width="2"
                          >
                            <path
                              d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"
                            />
                            <circle cx="12" cy="12" r="3" />
                          </svg>
                        </button>
                        <button
                          type="button"
                          title="Edit booking"
                          class="rounded-lg p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700 dark:hover:bg-surface-gray-7"
                          @click="openRowDetail(b)"
                        >
                          <svg
                            class="size-4"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            stroke-width="2"
                          >
                            <path d="M12 20h9" />
                            <path
                              d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"
                            />
                          </svg>
                        </button>
                        <button
                          type="button"
                          title="More actions"
                          class="rounded-lg p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700 dark:hover:bg-surface-gray-7"
                          @click.stop="
                            openActionMenuId =
                              openActionMenuId === b.name ? '' : b.name
                          "
                        >
                          ···
                        </button>
                      </div>

                      <!-- Row Actions Popover -->
                      <div
                        v-if="openActionMenuId === b.name"
                        class="absolute right-4 top-10 z-20 w-36 rounded-xl border border-gray-200 bg-white py-1 text-left shadow-lg dark:border-surface-gray-6 dark:bg-surface-gray-8"
                      >
                        <button
                          type="button"
                          class="flex w-full items-center gap-2 px-3 py-1.5 text-xs text-gray-700 hover:bg-gray-50 dark:text-ink-white dark:hover:bg-surface-gray-7"
                          @click="openActionAndClose(b, 'view')"
                        >
                          {{ __('View details') }}
                        </button>
                        <button
                          type="button"
                          class="flex w-full items-center gap-2 px-3 py-1.5 text-xs text-gray-700 hover:bg-gray-50 dark:text-ink-white dark:hover:bg-surface-gray-7"
                          @click="openActionAndClose(b, 'edit')"
                        >
                          {{ __('Edit booking') }}
                        </button>
                        <button
                          v-if="canDeleteBookings"
                          type="button"
                          class="flex w-full items-center gap-2 px-3 py-1.5 text-xs text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30"
                          @click="openActionAndClose(b, 'delete')"
                        >
                          {{ __('Delete booking') }}
                        </button>
                      </div>
                    </td>
                  </tr>
                  <tr v-if="!bookings.length">
                    <td
                      colspan="8"
                      class="py-12 text-center text-xs text-gray-400"
                    >
                      {{
                        __(
                          'No appointment bookings found matching current filters.',
                        )
                      }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- Bottom Pagination Bar -->
            <div
              class="flex flex-wrap items-center justify-between gap-3 border-t border-gray-100 p-4 text-xs text-gray-500 dark:border-surface-gray-7"
            >
              <div>
                {{ showingRangeText }}
              </div>

              <div class="flex flex-wrap items-center gap-3">
                <div class="flex items-center gap-1.5">
                  <span>{{ __('Rows per page') }}</span>
                  <select
                    :value="pageSize"
                    class="rounded-lg border border-gray-200 bg-white px-2 py-1 text-xs font-medium text-gray-700 dark:border-surface-gray-6 dark:bg-surface-gray-9 dark:text-ink-white"
                    @change="changePageSize(Number($event.target.value))"
                  >
                    <option :value="20">20</option>
                    <option :value="50">50</option>
                    <option :value="100">100</option>
                  </select>
                </div>

                <div class="flex items-center gap-1">
                  <button
                    type="button"
                    :disabled="currentPage <= 1"
                    class="rounded-lg border border-gray-200 px-2 py-1 text-xs font-semibold hover:bg-gray-50 disabled:opacity-40"
                    @click="goToPage(currentPage - 1)"
                  >
                    ‹
                  </button>
                  <button
                    v-for="p in visiblePages"
                    :key="p"
                    type="button"
                    class="rounded-lg px-2.5 py-1 text-xs font-semibold transition"
                    :class="
                      currentPage === p
                        ? 'bg-purple-600 text-white'
                        : 'border border-gray-200 text-gray-600 hover:bg-gray-50'
                    "
                    @click="goToPage(p)"
                  >
                    {{ p }}
                  </button>
                  <button
                    type="button"
                    :disabled="currentPage >= totalPages"
                    class="rounded-lg border border-gray-200 px-2 py-1 text-xs font-semibold hover:bg-gray-50 disabled:opacity-40"
                    @click="goToPage(currentPage + 1)"
                  >
                    ›
                  </button>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Right-side Booking Hub Settings Panel -->
    <BookingHubSettingsPanel
      v-if="showSettingsPanel"
      :all-sources="allSources.length ? allSources : sources"
      :settings="hubSettings"
      :can-manage="canManageSources"
      :can-admin="isAdminUser"
      @update-setting="handleSettingUpdate"
      @toggle-source="handleToggleSource"
      @add-source="showAddSourceModal = true"
      @close="showSettingsPanel = false"
    />

    <!-- Delete Confirmation Modal -->
    <div
      v-if="deleteModalIds.length"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
    >
      <div
        class="w-full max-w-md rounded-2xl border border-gray-200 bg-white p-5 shadow-xl dark:border-surface-gray-7 dark:bg-surface-gray-8"
      >
        <div class="flex items-start justify-between gap-3">
          <div class="flex items-start gap-3">
            <div
              class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-rose-50 text-rose-500"
            >
              <svg
                class="size-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
              >
                <polyline points="3 6 5 6 21 6" />
                <path
                  d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"
                />
              </svg>
            </div>
            <div>
              <h3 class="text-sm font-bold text-gray-900 dark:text-ink-white">
                <template v-if="hubSettings.delete_behavior === 'Soft Delete'">
                  {{
                    deleteModalIds.length === 1
                      ? __('Soft-delete this booking?')
                      : __(`Soft-delete ${deleteModalIds.length} bookings?`)
                  }}
                </template>
                <template v-else>
                  {{
                    deleteModalIds.length === 1
                      ? __('Permanently delete this booking?')
                      : __(
                          `Permanently delete ${deleteModalIds.length} bookings?`,
                        )
                  }}
                </template>
              </h3>
              <p class="mt-1 text-xs text-gray-500 dark:text-ink-gray-4">
                {{
                  hubSettings.delete_behavior === 'Soft Delete'
                    ? __(
                        'Soft Delete marks selected bookings as Cancelled and logs an audit note without permanently removing records.',
                      )
                    : __(
                        'This booking will be permanently removed from the system. This action cannot be undone.',
                      )
                }}
              </p>
            </div>
          </div>
          <button
            type="button"
            class="text-gray-400 hover:text-gray-600"
            @click="deleteModalIds = []"
          >
            ×
          </button>
        </div>

        <div class="mt-5 flex justify-end gap-2">
          <button
            type="button"
            class="rounded-xl border border-gray-200 bg-white px-4 py-2 text-xs font-semibold text-gray-700 hover:bg-gray-50"
            @click="deleteModalIds = []"
          >
            {{ __('Cancel') }}
          </button>
          <button
            type="button"
            :disabled="deleting"
            class="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
            @click="confirmDeleteBookings"
          >
            {{
              deleting
                ? __('Processing...')
                : hubSettings.delete_behavior === 'Soft Delete'
                  ? __('Soft Delete')
                  : __('Delete')
            }}
          </button>
        </div>
      </div>
    </div>

    <!-- Add Source Modal -->
    <AddSourceModal v-model="showAddSourceModal" @created="fetchData" />

    <!-- Booking Detail Modal -->
    <BookingDetailModal
      v-model="showDetailModal"
      :booking-id="selectedBookingId"
      @updated="onBookingMutated"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { call } from 'frappe-ui'
import AddSourceModal from '@/components/Modals/AddSourceModal.vue'
import BookingDetailModal from '@/components/Modals/BookingDetailModal.vue'
import BookingHubCalendarView from '@/components/BookingHub/BookingHubCalendarView.vue'
import BookingHubSettingsPanel from '@/components/BookingHub/BookingHubSettingsPanel.vue'
import { sessionStore } from '@/stores/session'
import { usersStore } from '@/stores/users'
import {
  exportBookingsToCsv,
  formatBookingDate,
  getSourceFilterOptions,
  getSourceLogoConfig,
  getSubmissionTypeForSourceFilter,
} from '@/utils/bookingHub'

const router = useRouter()
const { user } = sessionStore()
const { isAdmin, isManager } = usersStore()
const isAdminUser = computed(() => isAdmin() || user === 'Administrator')
const canManageSources = computed(() => isAdminUser.value || isManager())
const canManageBookings = computed(() => {
  if (hubSettings.manage_bookings === 'Administrator Only') {
    return isAdminUser.value
  }
  if (hubSettings.manage_bookings === 'Manager & Administrator') {
    return isAdminUser.value || isManager()
  }
  return true
})
const canDeleteBookings = computed(() => {
  if (hubSettings.delete_bookings === 'Administrator Only') {
    return isAdminUser.value
  }
  return isAdminUser.value || isManager()
})

const loading = ref(false)
const showAddSourceModal = ref(false)
const showDetailModal = ref(false)
const showCalendarView = ref(false)
const showSettingsPanel = ref(true)
const selectedBookingId = ref('')
const calendarRefreshKey = ref(0)

const metrics = reactive({
  total_bookings: 0,
  new_bookings: 0,
  upcoming_appointments: 0,
  confirmed_appointments: 0,
  completed_appointments: 0,
  cancelled_appointments: 0,
})

const hubSettings = reactive({
  view_bookings: 'All CRM Users',
  manage_bookings: 'Manager & Administrator',
  delete_bookings: 'Administrator Only',
  timezone: 'Asia/Kolkata',
  date_format: 'MMM DD, YYYY',
  delete_behavior: 'Soft Delete',
})

const sources = ref([])
const allSources = ref([])
const sourceFilterOptions = computed(() =>
  getSourceFilterOptions(sources.value),
)
const bookings = ref([])
const totalBookingsCount = ref(0)
const pageSize = ref(20)
const currentPage = ref(1)
const selectedSourceFilter = ref('All')
const selectedDateFilter = ref('')
const searchQuery = ref('')

const selectedBookingIds = ref([])
const bulkStatusChoice = ref('')
const openActionMenuId = ref('')
const deleteModalIds = ref([])
const deleting = ref(false)

const totalPages = computed(() =>
  Math.max(1, Math.ceil(totalBookingsCount.value / pageSize.value)),
)

const visiblePages = computed(() => {
  const total = totalPages.value
  const pages = []
  for (let i = 1; i <= Math.min(total, 5); i++) {
    pages.push(i)
  }
  return pages
})

const showingRangeText = computed(() => {
  if (!totalBookingsCount.value) return 'Showing 0 of 0 bookings'
  const start = (currentPage.value - 1) * pageSize.value + 1
  const end = Math.min(
    currentPage.value * pageSize.value,
    totalBookingsCount.value,
  )
  return `Showing ${start}-${end} of ${totalBookingsCount.value} bookings`
})

const allVisibleSelected = computed(
  () =>
    bookings.value.length > 0 &&
    bookings.value.every((b) => selectedBookingIds.value.includes(b.name)),
)

onMounted(() => {
  fetchData()
})

async function fetchData() {
  loading.value = true
  try {
    await Promise.all([fetchSummary(), fetchSettings(), fetchBookings()])
  } finally {
    loading.value = false
  }
}

async function fetchSummary() {
  try {
    const res = await call('crm.api.booking_hub.get_booking_hub_summary')
    if (res && res.metrics) {
      metrics.total_bookings = res.metrics.total_bookings || 0
      metrics.new_bookings = res.metrics.new_bookings || 0
      metrics.upcoming_appointments = res.metrics.upcoming_appointments || 0
      metrics.confirmed_appointments = res.metrics.confirmed_appointments || 0
      metrics.completed_appointments = res.metrics.completed_appointments || 0
      metrics.cancelled_appointments = res.metrics.cancelled_appointments || 0
      sources.value = res.sources || []
      allSources.value = res.all_sources || res.sources || []
    }
  } catch (err) {
    console.error('Error fetching summary:', err)
  }
}

async function fetchSettings() {
  try {
    const res = await call('crm.api.booking_hub.get_booking_hub_settings')
    if (res && typeof res === 'object') {
      Object.assign(hubSettings, res)
    }
  } catch (err) {
    console.error('Error fetching Booking Hub settings:', err)
  }
}

async function fetchBookings() {
  try {
    const start = (currentPage.value - 1) * pageSize.value
    const res = await call('crm.api.booking_hub.get_bookings', {
      source_id:
        selectedSourceFilter.value === 'All' ? '' : selectedSourceFilter.value,
      booking_status: 'all',
      submission_type: getSubmissionTypeForSourceFilter(
        selectedSourceFilter.value,
        sources.value,
      ),
      search: searchQuery.value,
      appointment_date: selectedDateFilter.value || '',
      timezone: hubSettings.timezone || '',
      page_length: pageSize.value,
      start,
    })
    if (res) {
      bookings.value = res.bookings || []
      totalBookingsCount.value = res.total_count || 0
      selectedBookingIds.value = []
    }
  } catch (err) {
    console.error('Error fetching bookings:', err)
  }
}

let searchDebounce = null
function onSearch() {
  clearTimeout(searchDebounce)
  searchDebounce = setTimeout(() => {
    currentPage.value = 1
    fetchBookings()
  }, 300)
}

function onFilterChange() {
  currentPage.value = 1
  fetchBookings()
}

function changePageSize(size) {
  pageSize.value = size
  currentPage.value = 1
  fetchBookings()
}

function goToPage(page) {
  if (page < 1 || page > totalPages.value) return
  currentPage.value = page
  fetchBookings()
}

function onCalendarDateSelected(dateStr) {
  selectedDateFilter.value = dateStr
  showCalendarView.value = false
  currentPage.value = 1
  fetchBookings()
}

function clearDateFilter() {
  selectedDateFilter.value = ''
  currentPage.value = 1
  fetchBookings()
}

function onBookingMutated() {
  calendarRefreshKey.value += 1
  fetchData()
}

function toggleRowSelection(id) {
  if (selectedBookingIds.value.includes(id)) {
    selectedBookingIds.value = selectedBookingIds.value.filter((x) => x !== id)
  } else {
    selectedBookingIds.value = [...selectedBookingIds.value, id]
  }
}

function toggleSelectAll() {
  if (allVisibleSelected.value) {
    selectedBookingIds.value = []
  } else {
    selectedBookingIds.value = bookings.value.map((b) => b.name)
  }
}

async function applyBulkStatus() {
  if (!bulkStatusChoice.value || !selectedBookingIds.value.length) return
  try {
    await call('crm.api.booking_hub.bulk_update_booking_status', {
      booking_ids: selectedBookingIds.value,
      status: bulkStatusChoice.value,
    })
    bulkStatusChoice.value = ''
    onBookingMutated()
  } catch (err) {
    console.error('Bulk status update failed:', err)
  }
}

function promptDeleteBookings(ids) {
  deleteModalIds.value = [...ids]
}

async function confirmDeleteBookings() {
  if (!deleteModalIds.value.length) return
  deleting.value = true
  try {
    await call('crm.api.booking_hub.delete_bookings', {
      booking_ids: deleteModalIds.value,
    })
    deleteModalIds.value = []
    onBookingMutated()
  } catch (err) {
    console.error('Delete failed:', err)
  } finally {
    deleting.value = false
  }
}

function openActionAndClose(booking, action) {
  openActionMenuId.value = ''
  if (action === 'delete') {
    promptDeleteBookings([booking.name])
    return
  }
  openRowDetail(booking)
}

async function handleSettingUpdate({ key, value }) {
  hubSettings[key] = value
  try {
    await call('crm.api.booking_hub.save_booking_hub_settings', {
      settings: { [key]: value },
    })
    if (key === 'timezone') {
      calendarRefreshKey.value += 1
      fetchBookings()
    }
  } catch (err) {
    console.error('Failed to save Booking Hub setting:', err)
  }
}

async function handleToggleSource(src) {
  try {
    await call('crm.api.booking_hub.toggle_source_status', {
      source_id: src.name || src.source_id,
      is_active: src.is_active ? 0 : 1,
    })
    fetchData()
  } catch (err) {
    console.error('Failed to toggle source status:', err)
  }
}

function exportCsv() {
  const csv = exportBookingsToCsv(bookings.value)
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', 'booking-hub-export.csv')
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

function navigateToSource(sourceId) {
  router.push(`/booking-hub/source/${sourceId}`)
}

function openBookingDetail(id) {
  selectedBookingId.value = id
  showDetailModal.value = true
}

function openRowDetail(booking) {
  if (booking?.record_type === 'candidate_application') {
    router.push({
      name: 'CandidateApplicationDetail',
      params: { applicationId: booking.name },
    })
    return
  }
  openBookingDetail(booking.name)
}

function sourceBadgeClass(name) {
  const n = (name || '').toLowerCase()
  if (n.includes('workforce') || n.includes('staffing')) {
    return 'bg-gray-100 text-gray-800 border border-gray-200 dark:bg-gray-800 dark:text-gray-200'
  }
  if (n.includes('smrikaam')) {
    return 'bg-purple-50 text-purple-700 border border-purple-100 dark:bg-purple-950 dark:text-purple-300'
  }
  if (n.includes('bitxhift')) {
    return 'bg-blue-50 text-blue-700 border border-blue-100 dark:bg-blue-950 dark:text-blue-300'
  }
  return 'bg-gray-100 text-gray-700 border border-gray-200 dark:bg-gray-800 dark:text-gray-300'
}

function statusBadgeClass(status) {
  switch (status) {
    case 'Connected':
      return 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
    case 'Testing':
      return 'bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300'
    case 'Connection Failed':
      return 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
    case 'Inactive':
      return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'
    default:
      return 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
  }
}

function bookingStatusBadgeClass(status) {
  switch (status) {
    case 'New':
      return 'bg-purple-50 text-purple-700 dark:bg-purple-950 dark:text-purple-300'
    case 'Upcoming':
      return 'bg-sky-50 text-sky-700 dark:bg-sky-950 dark:text-sky-300'
    case 'Confirmed':
      return 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
    case 'Completed':
      return 'bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-300'
    case 'Cancelled':
      return 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
    case 'Rescheduled':
      return 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
    default:
      return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'
  }
}
</script>
