<template>
  <div
    class="flex h-full flex-col overflow-y-auto bg-[#f4f7fb] dark:bg-surface-gray-9"
  >
    <!-- Breadcrumbs and Header -->
    <header
      class="border-b border-slate-200/80 bg-white px-6 py-4 dark:border-outline-gray-7 dark:bg-surface-gray-9"
    >
      <!-- Breadcrumb navigation -->
      <div class="mb-2 flex items-center gap-1.5 text-xs text-[#71829b]">
        <router-link
          to="/dashboard"
          class="flex items-center hover:text-[#102a50] dark:hover:text-ink-gray-3"
        >
          <LucideHome class="size-3.5 text-[#71829b]" />
        </router-link>
        <span>&gt;</span>
        <span>{{ __('Calling') }}</span>
        <span>/</span>
        <span class="font-semibold text-[#102a50] dark:text-ink-white">{{
          __('Dial Pad')
        }}</span>
      </div>

      <!-- Main Header Row -->
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div class="flex items-center gap-2.5">
            <div
              class="flex size-8 items-center justify-center rounded-xl border border-blue-200/70 bg-[#eef5ff] text-[#1a73e8]"
            >
              <PhoneIcon class="size-4" />
            </div>
            <h1
              class="text-xl font-bold tracking-tight text-[#102a50] dark:text-ink-white"
            >
              {{ __('Dial Pad') }}
            </h1>
          </div>
          <p class="mt-1 text-xs text-[#71829b]">
            {{
              __(
                'One platform. Zero boundaries. All calls, logs, transcripts and coaching — you just talk.',
              )
            }}
          </p>
        </div>

        <!-- Top Right: Provider & From / Caller ID Dropdown -->
        <div class="flex flex-wrap items-center gap-2.5 relative">
          <div
            v-if="isJustCallEnabled"
            class="flex items-center gap-1.5 rounded-xl border border-slate-200/90 bg-white px-3 py-1.5 text-xs shadow-2xs dark:border-outline-gray-7 dark:bg-surface-gray-8"
          >
            <span class="text-[#71829b]">{{ __('Provider:') }}</span>
            <select
              v-model="selectedProvider"
              class="bg-transparent font-semibold text-[#102a50] focus:outline-none dark:text-ink-white"
            >
              <option value="Twilio">Twilio</option>
              <option value="JustCall">JustCall</option>
            </select>
          </div>
          <template v-if="selectedProvider === 'JustCall'">
            <Dropdown
              v-if="justCallNumbers.length > 1"
              :options="justCallDropdownOptions"
            >
              <button
                type="button"
                class="flex items-center gap-2 rounded-xl border border-slate-200/90 bg-white px-3 py-1.5 text-xs font-medium text-[#102a50] shadow-2xs hover:border-blue-200 hover:bg-[#eef5ff]/50 dark:border-outline-gray-7 dark:bg-surface-gray-8 dark:text-ink-gray-2"
              >
                <span class="text-[#71829b]">{{ __('JustCall:') }}</span>
                <span class="font-semibold text-[#102a50] dark:text-ink-white">
                  {{ selectedJustCallNumber || __('Select number') }}
                </span>
                <span class="lucide-chevron-down size-3.5 text-[#71829b]" />
              </button>
            </Dropdown>
            <div
              v-else-if="justCallNumbers.length === 1"
              class="flex items-center gap-2 rounded-xl border border-slate-200/90 bg-white px-3 py-1.5 text-xs font-medium text-[#102a50] shadow-2xs dark:border-outline-gray-7 dark:bg-surface-gray-8 dark:text-ink-gray-2"
            >
              <span class="text-[#71829b]">{{ __('JustCall:') }}</span>
              <span class="font-semibold text-[#102a50] dark:text-ink-white">
                {{ selectedJustCallNumber }}
              </span>
            </div>
            <div
              v-else
              class="flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800"
            >
              <span>{{ __('No JustCall number synced') }}</span>
            </div>
          </template>
          <template v-else>
            <!-- Dropdown when multiple authorized numbers exist -->
            <Dropdown
              v-if="callerIds.length > 1"
              :options="callerIdDropdownOptions"
            >
              <button
                type="button"
                class="flex items-center gap-2 rounded-xl border border-slate-200/90 bg-white px-3 py-1.5 text-xs font-medium text-[#102a50] shadow-2xs hover:border-blue-200 hover:bg-[#eef5ff]/50 dark:border-outline-gray-7 dark:bg-surface-gray-8 dark:text-ink-gray-2"
              >
                <span class="text-[#71829b]">{{ __('From:') }}</span>
                <span class="font-semibold text-[#102a50] dark:text-ink-white">
                  {{ selectedCallerId?.label }}
                </span>
                <span class="lucide-chevron-down size-3.5 text-[#71829b]" />
              </button>
            </Dropdown>

            <!-- Single authorized number: display directly without dropdown -->
            <div
              v-else-if="callerIds.length === 1 && selectedCallerId"
              class="flex items-center gap-2 rounded-xl border border-slate-200/90 bg-white px-3 py-1.5 text-xs font-medium text-[#102a50] shadow-2xs dark:border-outline-gray-7 dark:bg-surface-gray-8 dark:text-ink-gray-2"
            >
              <span class="text-[#71829b]">{{ __('From:') }}</span>
              <span class="font-semibold text-[#102a50] dark:text-ink-white">
                {{ selectedCallerId.label }}
              </span>
            </div>

            <!-- Loading state -->
            <div
              v-else-if="loadingCallerIds"
              class="flex items-center gap-2 rounded-xl border border-slate-200/90 bg-white px-3 py-1.5 text-xs font-medium text-[#71829b] dark:border-outline-gray-7"
            >
              <span>{{ __('Loading caller ID...') }}</span>
            </div>

            <!-- Configuration error / No authorized numbers available -->
            <div
              v-else
              class="flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 dark:border-amber-800/40 dark:bg-amber-950/30 dark:text-amber-300"
              :title="
                callerIdError ||
                __('No authorized Twilio caller ID numbers configured.')
              "
            >
              <span
                class="lucide-alert-circle size-3.5 text-amber-600 dark:text-amber-400"
              />
              <span>{{ __('No caller ID configured') }}</span>
            </div>
          </template>
        </div>
      </div>
    </header>

    <!-- Main 3-Column Layout -->
    <div class="flex-1 p-5 sm:p-6">
      <div class="grid grid-cols-1 gap-5 lg:grid-cols-12 items-start">
        <!-- ========================================== -->
        <!-- COLUMN 1: LEFT (Keypad & My Task Numbers) -->
        <!-- ========================================== -->
        <div class="flex flex-col gap-5 lg:col-span-4">
          <!-- Keypad Card -->
          <div
            class="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm shadow-blue-900/5 dark:border-outline-gray-7 dark:bg-surface-gray-8"
          >
            <!-- Number Input & Country Code -->
            <div class="mb-4">
              <div
                class="flex items-center gap-2 rounded-xl bg-[#082348] p-1.5 shadow-xs"
              >
                <!-- Country Code Selector Dropdown -->
                <Dropdown :options="countryCodeOptions">
                  <button
                    type="button"
                    class="flex items-center gap-1.5 rounded-lg bg-[#103460] px-2.5 py-1.5 text-xs font-semibold text-white transition hover:bg-[#164278]"
                  >
                    <img
                      :src="`https://flagcdn.com/w40/${selectedCountry.iso.toLowerCase()}.png`"
                      :alt="selectedCountry.iso"
                      class="h-3.5 w-5 rounded-[2px] object-cover"
                    />
                    <span>{{ selectedCountry.code }}</span>
                    <span class="lucide-chevron-down size-3 text-slate-300" />
                  </button>
                </Dropdown>

                <!-- Phone input -->
                <div
                  class="flex flex-1 items-center rounded-lg bg-white px-2.5 py-1"
                >
                  <input
                    v-model="inputNumber"
                    type="tel"
                    :placeholder="__('Enter number')"
                    class="w-full bg-transparent text-sm font-semibold text-[#102a50] placeholder:text-slate-400 focus:outline-none"
                    @keydown.enter.prevent="handleCallButton"
                  />

                  <!-- Clear / Backspace button -->
                  <button
                    v-if="inputNumber"
                    type="button"
                    class="p-1 text-slate-400 hover:text-[#102a50]"
                    @click="backspaceDigit"
                  >
                    <LucideDelete class="size-4" />
                  </button>
                </div>
              </div>

              <!-- Prefix / Paste / Enter Hint -->
              <p
                class="mt-2 flex flex-wrap items-center gap-2 px-1 text-[11px] text-[#71829b]"
              >
                <span>
                  {{ __('Prefix') }}
                  <span
                    class="font-semibold text-[#102a50] dark:text-ink-white"
                    >{{ selectedCountry.code }}</span
                  >
                </span>
                <span>•</span>
                <span class="font-medium text-[#1a73e8]">{{
                  __('Ctrl+V to paste')
                }}</span>
                <span>•</span>
                <span class="font-medium text-[#1a73e8]">{{
                  __('Enter to call')
                }}</span>
              </p>
            </div>

            <!-- 3x4 Dialpad Grid -->
            <div class="grid grid-cols-3 gap-2.5">
              <button
                v-for="k in keypadKeys"
                :key="k.digit"
                type="button"
                class="flex h-13 flex-col items-center justify-center rounded-xl border border-slate-200/70 bg-[#f8fafd] transition-all hover:border-blue-200 hover:bg-[#eef5ff] active:scale-95 dark:border-outline-gray-7 dark:bg-surface-gray-9 dark:hover:bg-surface-gray-8"
                @click="pressKeypad(k.digit)"
              >
                <span
                  class="text-base font-bold text-[#102a50] dark:text-ink-white"
                >
                  {{ k.digit }}
                </span>
                <span
                  v-if="k.letters"
                  class="text-[9px] font-semibold tracking-wider text-[#71829b]"
                >
                  {{ k.letters }}
                </span>
              </button>
            </div>

            <!-- Call Action Button & Status -->
            <div class="mt-5 flex flex-col items-center justify-center gap-2">
              <button
                type="button"
                class="flex size-14 items-center justify-center rounded-full bg-[#1a73e8] text-white shadow-lg shadow-blue-500/25 transition-all hover:bg-[#1666c5] active:scale-95 disabled:opacity-50"
                :disabled="isCallActive"
                @click="handleCallButton($event)"
              >
                <PhoneIcon class="size-6 text-white" />
              </button>
              <div
                class="flex items-center gap-1.5 text-xs font-semibold text-[#102a50] dark:text-ink-gray-3"
              >
                <span>{{ isCallActive ? __('On Call') : __('Ready') }}</span>
                <span
                  class="size-2 rounded-full"
                  :class="
                    isCallActive
                      ? 'bg-emerald-500 animate-pulse'
                      : 'bg-emerald-500'
                  "
                />
              </div>
            </div>
          </div>

          <!-- My Task Numbers Section -->
          <div
            class="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm shadow-blue-900/5 dark:border-outline-gray-7 dark:bg-surface-gray-8"
          >
            <!-- Header -->
            <div
              class="mb-3 flex items-center justify-between border-b border-slate-100 pb-2.5 dark:border-outline-gray-7"
            >
              <div class="flex items-center gap-2">
                <LucideUsers class="size-4 text-[#1a73e8]" />
                <span
                  class="text-xs font-bold text-[#102a50] dark:text-ink-white"
                >
                  {{ __('My Task Numbers') }}
                </span>
                <span class="text-slate-300">•</span>
                <span class="text-xs font-bold text-[#1a73e8]">
                  {{ filteredTaskNumbers.length }}
                </span>
              </div>

              <!-- Filter Dropdown -->
              <Dropdown :options="taskFilterOptions">
                <button
                  type="button"
                  class="flex items-center gap-1 text-xs font-semibold text-[#102a50] hover:text-[#1a73e8] dark:text-ink-gray-4 dark:hover:text-ink-white"
                >
                  <span>{{ currentTaskFilterLabel }}</span>
                  <span class="lucide-chevron-down size-3" />
                </button>
              </Dropdown>
            </div>

            <!-- Prospect Numbers List -->
            <div class="max-h-84 space-y-2 overflow-y-auto pr-1">
              <div
                v-if="loadingTasks"
                class="py-6 text-center text-xs text-[#71829b]"
              >
                {{ __('Loading assigned prospects...') }}
              </div>

              <div
                v-else-if="filteredTaskNumbers.length === 0"
                class="py-8 text-center text-xs text-[#71829b]"
              >
                {{ __('No assigned task numbers found.') }}
              </div>

              <div
                v-for="item in filteredTaskNumbers"
                :key="item.name"
                class="group flex items-center justify-between gap-3 rounded-xl border border-transparent bg-[#f8fafd] px-3 py-2.5 transition-colors hover:border-blue-200/80 hover:bg-[#eef5ff]/70 dark:border-outline-gray-7 dark:bg-surface-gray-9 dark:hover:bg-surface-gray-8"
              >
                <div class="flex items-center gap-2.5 min-w-0 flex-1">
                  <!-- Colored Avatar Initials -->
                  <div
                    class="flex size-8 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white shadow-xs"
                    :style="{
                      backgroundColor: getAvatarColor(item.contact_name),
                    }"
                  >
                    {{ getInitials(item.contact_name) }}
                  </div>

                  <!-- Details -->
                  <div class="min-w-0 flex-1">
                    <p
                      class="truncate text-xs font-semibold text-[#102a50] dark:text-ink-white"
                    >
                      {{ item.contact_name }}
                    </p>
                    <p class="truncate text-[11px] text-[#71829b]">
                      {{
                        item.organization || item.designation || __('Prospect')
                      }}
                    </p>
                  </div>
                </div>

                <!-- Phone number & Call Icon -->
                <div class="flex items-center gap-2 shrink-0">
                  <span
                    class="font-mono text-xs text-[#102a50] dark:text-ink-gray-3"
                  >
                    {{ item.mobile_no || item.phone }}
                  </span>
                  <button
                    type="button"
                    class="flex size-7 items-center justify-center rounded-full bg-white text-[#1a73e8] shadow-2xs transition hover:bg-[#1a73e8] hover:text-white dark:bg-surface-gray-8 dark:text-blue-400"
                    :tooltip="__('Call now')"
                    @click="dialProspect(item, $event)"
                  >
                    <PhoneIcon class="size-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ========================================== -->
        <!-- COLUMN 2: CENTER (Ready to Call / Active Call) -->
        <!-- ========================================== -->
        <div
          class="relative flex min-h-[480px] flex-col items-center justify-center overflow-hidden rounded-2xl border border-slate-200/80 bg-gradient-to-b from-white via-[#f9fbff] to-[#eef5ff] p-6 shadow-sm shadow-blue-900/5 dark:border-outline-gray-7 dark:bg-surface-gray-8/50 lg:col-span-5"
        >
          <!-- Subtle Decorative Bottom Wave -->
          <svg
            v-if="!isCallActive"
            class="pointer-events-none absolute inset-x-0 bottom-0 w-full opacity-55"
            viewBox="0 0 800 120"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M0 70 C 200 20, 400 110, 600 50 C 700 20, 760 45, 800 30 L 800 120 L 0 120 Z"
              fill="#dce9fc"
            />
          </svg>

          <!-- 1. Idle State: Ready to call -->
          <div
            v-if="!isCallActive"
            class="relative flex flex-col items-center justify-center text-center py-16"
          >
            <div
              class="mb-4 flex size-24 items-center justify-center rounded-full border border-dashed border-blue-200/90 bg-white/60"
            >
              <div
                class="flex size-16 items-center justify-center rounded-full border border-blue-200/70 bg-[#eef5ff] text-[#1a73e8] shadow-xs"
              >
                <PhoneIcon class="size-7 text-[#1a73e8]" />
              </div>
            </div>
            <h3 class="text-base font-bold text-[#102a50] dark:text-ink-white">
              {{ __('Ready to call') }}
            </h3>
            <p class="mt-1 text-xs text-[#71829b]">
              {{ __('Enter a number and press the call button') }}
            </p>
          </div>

          <!-- 2. Active Call State: Dark Floating Card (Matches Reference Image Exactly) -->
          <div
            v-else
            class="relative flex w-full max-w-[340px] flex-col items-center rounded-3xl bg-[#172133] p-6 text-white shadow-2xl border border-slate-700/60"
          >
            <!-- Top Status Bar: Status, Timer, Signal -->
            <div class="mb-4 flex w-full items-center justify-between text-xs">
              <div class="flex items-center gap-1.5 font-medium">
                <span
                  class="size-2 rounded-full bg-emerald-400 animate-pulse"
                />
                <span class="text-slate-200">
                  {{
                    state.status === 'initiating'
                      ? __('Connecting...')
                      : state.status === 'ringing'
                        ? __('Ringing...')
                        : __('On Call')
                  }}
                </span>
                <span class="text-slate-400 ml-1 font-mono text-[11px]">
                  {{ state.duration || '00:00:00' }}
                </span>
              </div>

              <!-- Signal Strength Bars -->
              <div class="flex items-end gap-0.5">
                <span class="h-1.5 w-0.5 rounded-full bg-emerald-400" />
                <span class="h-2.5 w-0.5 rounded-full bg-emerald-400" />
                <span class="h-3.5 w-0.5 rounded-full bg-emerald-400" />
                <span class="h-4.5 w-0.5 rounded-full bg-emerald-400" />
              </div>
            </div>

            <!-- Large Circular Initials Avatar -->
            <div
              class="my-3 flex size-20 items-center justify-center rounded-full text-2xl font-bold shadow-md"
              :style="{ backgroundColor: getAvatarColor(activeProspectName) }"
            >
              {{ getInitials(activeProspectName) }}
            </div>

            <!-- Phone Number -->
            <div class="mt-2 text-xl font-bold tracking-wide text-white">
              {{ state.phoneNumber || __('Unknown') }}
            </div>

            <!-- Contact Name with Phone Icon -->
            <div class="mt-1 flex items-center gap-1 text-xs text-slate-300">
              <PhoneIcon class="size-3 text-slate-400" />
              <span>{{ activeProspectName }}</span>
            </div>

            <!-- Company Name -->
            <div class="mt-0.5 text-xs text-slate-400">
              {{
                state.contact?.organization ||
                activeProspectCompany ||
                __('Prospect')
              }}
            </div>

            <!-- Control Buttons: Mute, Keypad, Notes -->
            <div class="my-6 flex items-center justify-center gap-6">
              <!-- Mute -->
              <div class="flex flex-col items-center gap-1.5">
                <button
                  type="button"
                  class="flex size-11 items-center justify-center rounded-full transition-colors"
                  :class="
                    state.muted
                      ? 'bg-red-600 text-white'
                      : 'bg-slate-700/80 text-slate-200 hover:bg-slate-600'
                  "
                  @click="toggleMute"
                >
                  <LucideMicOff v-if="state.muted" class="size-5" />
                  <LucideMic v-else class="size-5" />
                </button>
                <span class="text-[11px] text-slate-400">{{ __('Mute') }}</span>
              </div>

              <!-- In-call Keypad -->
              <div class="flex flex-col items-center gap-1.5">
                <button
                  type="button"
                  class="flex size-11 items-center justify-center rounded-full transition-colors"
                  :class="
                    showInCallKeypad
                      ? 'bg-slate-500 text-white'
                      : 'bg-slate-700/80 text-slate-200 hover:bg-slate-600'
                  "
                  @click="showInCallKeypad = !showInCallKeypad"
                >
                  <DialpadIcon class="size-5" />
                </button>
                <span class="text-[11px] text-slate-400">{{
                  __('Keypad')
                }}</span>
              </div>

              <!-- Notes Toggle -->
              <div class="flex flex-col items-center gap-1.5">
                <button
                  type="button"
                  class="flex size-11 items-center justify-center rounded-full bg-slate-700/80 text-slate-200 hover:bg-slate-600"
                  @click="focusNotesTextarea"
                >
                  <LucideFileText class="size-5" />
                </button>
                <span class="text-[11px] text-slate-400">{{
                  __('Notes')
                }}</span>
              </div>
            </div>

            <!-- In-call DTMF Keypad (Collapsible) -->
            <div
              v-if="showInCallKeypad"
              class="mb-4 grid w-full grid-cols-3 gap-1.5 rounded-xl bg-slate-800/80 p-2"
            >
              <button
                v-for="digit in dtmfDigits"
                :key="digit"
                type="button"
                class="h-8 rounded bg-slate-700/50 text-xs font-semibold text-white hover:bg-slate-600"
                @click="sendDigit(digit)"
              >
                {{ digit }}
              </button>
            </div>

            <!-- Decline / Hang Up Button -->
            <div class="flex flex-col items-center gap-1">
              <button
                type="button"
                class="flex size-14 items-center justify-center rounded-full bg-[#ef4444] text-white shadow-lg transition-transform hover:bg-[#dc2626] active:scale-95"
                @click="endCall"
              >
                <PhoneIcon class="size-6 rotate-[135deg] text-white" />
              </button>
              <span class="text-[11px] text-slate-400">{{
                __('Decline')
              }}</span>
            </div>
          </div>
        </div>

        <!-- ========================================== -->
        <!-- COLUMN 3: RIGHT (On the Call & Call Notes) -->
        <!-- ========================================== -->
        <div class="flex flex-col gap-5 lg:col-span-3">
          <!-- Top Card: ON THE CALL -->
          <div
            class="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm shadow-blue-900/5 dark:border-outline-gray-7 dark:bg-surface-gray-8"
          >
            <div class="mb-3 flex items-center justify-between">
              <div class="flex items-center gap-1.5">
                <PhoneIcon class="size-3.5 text-[#1a73e8]" />
                <h4
                  class="text-xs font-bold tracking-wider text-[#102a50] uppercase dark:text-ink-gray-3"
                >
                  {{ __('ON THE CALL') }}
                </h4>
              </div>
              <span
                class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
                :class="
                  isCallActive
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/70'
                    : 'bg-[#eef5ff] text-[#1a73e8] border border-blue-200/60'
                "
              >
                <span
                  class="size-1.5 rounded-full"
                  :class="
                    isCallActive
                      ? 'bg-emerald-500 animate-pulse'
                      : 'bg-[#1a73e8]'
                  "
                />
                {{
                  isCallActive
                    ? state.status === 'initiating'
                      ? __('Connecting')
                      : state.status === 'ringing'
                        ? __('Ringing')
                        : __('Connected')
                    : __('Ready')
                }}
              </span>
            </div>

            <div class="space-y-2.5 text-xs">
              <div
                class="flex items-center justify-between border-b border-slate-100 pb-2 dark:border-outline-gray-7"
              >
                <span class="text-[#71829b]">{{ __('Company') }}</span>
                <span
                  class="font-semibold text-[#102a50] dark:text-ink-white truncate max-w-[140px]"
                >
                  {{
                    state.contact?.organization || activeProspectCompany || '—'
                  }}
                </span>
              </div>
              <div
                class="flex items-center justify-between border-b border-slate-100 pb-2 dark:border-outline-gray-7"
              >
                <span class="text-[#71829b]">{{ __('Phone') }}</span>
                <span
                  class="font-mono font-semibold text-[#102a50] dark:text-ink-gray-2"
                >
                  {{ state.phoneNumber || inputNumber || '—' }}
                </span>
              </div>
              <div
                class="flex items-center justify-between border-b border-slate-100 pb-2 dark:border-outline-gray-7"
              >
                <span class="text-[#71829b]">{{ __('Attempt') }}</span>
                <span class="font-semibold text-[#102a50] dark:text-ink-white">
                  {{ __('1st call') }}
                </span>
              </div>
              <div class="flex items-center justify-between">
                <span class="text-[#71829b]">{{ __('Local time') }}</span>
                <span class="font-semibold text-[#102a50] dark:text-ink-white">
                  {{ localTimeString }}
                </span>
              </div>
            </div>
          </div>

          <!-- Bottom Card: CALL NOTES • AUTO -->
          <div
            class="flex flex-col rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm shadow-blue-900/5 dark:border-outline-gray-7 dark:bg-surface-gray-8"
          >
            <div class="mb-3 flex items-center gap-1.5">
              <LucideFileText class="size-3.5 text-[#1a73e8]" />
              <h4
                class="text-xs font-bold tracking-wider text-[#102a50] uppercase dark:text-ink-gray-3"
              >
                {{ __('CALL NOTES • AUTO') }}
              </h4>
            </div>

            <textarea
              ref="notesTextareaRef"
              v-model="callNotes"
              rows="7"
              :placeholder="__('Notes will appear here during the call...')"
              class="w-full resize-none rounded-xl border border-slate-200 bg-[#f8fafd] p-3 text-xs text-[#102a50] placeholder:text-slate-400 focus:border-[#1a73e8] focus:bg-white focus:outline-none dark:border-outline-gray-7 dark:bg-surface-gray-9 dark:text-ink-white dark:focus:bg-surface-gray-9"
              @input="handleNotesInput"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import PhoneIcon from '@/components/Icons/PhoneIcon.vue'
import DialpadIcon from '@/components/Icons/DialpadIcon.vue'
import LucideHome from '~icons/lucide/home'
import LucideDelete from '~icons/lucide/delete'
import LucideMic from '~icons/lucide/mic'
import LucideMicOff from '~icons/lucide/mic-off'
import LucideFileText from '~icons/lucide/file-text'
import LucideUsers from '~icons/lucide/users'
import { Dropdown, call, toast } from 'frappe-ui'
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useTelephonyCall } from '@/composables/useTelephonyCall'
import {
  defaultCallingMedium,
  justCallNumbersVersion,
  useTelephony,
} from '@/composables/telephony'
import {
  validateCallerIdsResponse,
  selectDefaultCallerId,
} from '@/utils/twilioCall'
import {
  buildJustCallDialerUrl,
  openJustCallDialerPopup,
} from '@/utils/justcallDialer'

const {
  state,
  isCallActive,
  initiateCall,
  endCall,
  toggleMute,
  sendDigit,
  updateNotes,
  setCallerId,
} = useTelephonyCall()

// State
const inputNumber = ref('')
const showInCallKeypad = ref(false)
const callNotes = computed({
  get: () => state.notes || '',
  set: (val) => {
    state.notes = val
  },
})
const notesTextareaRef = ref(null)
const loadingTasks = ref(false)
const taskNumbers = ref([])
const selectedTaskFilter = ref('All Assigned')

// Country code options
const countryCodes = [
  { code: '+91', iso: 'IN', label: 'India (+91)' },
  { code: '+1', iso: 'US', label: 'United States (+1)' },
  { code: '+44', iso: 'GB', label: 'United Kingdom (+44)' },
  { code: '+61', iso: 'AU', label: 'Australia (+61)' },
  { code: '+49', iso: 'DE', label: 'Germany (+49)' },
  { code: '+33', iso: 'FR', label: 'France (+33)' },
  { code: '+971', iso: 'AE', label: 'UAE (+971)' },
  { code: '+65', iso: 'SG', label: 'Singapore (+65)' },
  { code: '+43', iso: 'AT', label: 'Austria (+43)' },
  { code: '+41', iso: 'CH', label: 'Switzerland (+41)' },
]
const selectedCountry = ref(countryCodes[0])

const countryCodeOptions = countryCodes.map((c) => ({
  label: `${c.iso} ${c.code} (${c.label.split(' ')[0]})`,
  onClick: () => {
    selectedCountry.value = c
  },
}))

// Caller IDs
const { isEnabled: isProviderEnabled } = useTelephony()
const isJustCallEnabled = computed(() => isProviderEnabled('justcall'))
const selectedProvider = ref(
  defaultCallingMedium.value === 'JustCall' ? 'JustCall' : 'Twilio',
)
const justCallNumbers = ref([])
const selectedJustCallNumber = ref('')

const justCallDropdownOptions = computed(() =>
  justCallNumbers.value.map((n) => ({
    label: n.friendly_name
      ? `${n.phone_number} (${n.friendly_name})`
      : n.phone_number,
    onClick: () => {
      selectedJustCallNumber.value = n.phone_number
      setCallerId(n.phone_number, n.friendly_name || 'JustCall')
    },
  })),
)

const callerIds = ref([])
const selectedCallerId = ref(null)
const loadingCallerIds = ref(false)
const callerIdError = ref('')

const callerIdDropdownOptions = computed(() =>
  callerIds.value.map((cid) => ({
    label: cid.label,
    onClick: () => {
      selectedCallerId.value = cid
      setCallerId(cid.number, cid.label)
    },
  })),
)

// Keypad layout
const keypadKeys = [
  { digit: '1', letters: '' },
  { digit: '2', letters: 'ABC' },
  { digit: '3', letters: 'DEF' },
  { digit: '4', letters: 'GHI' },
  { digit: '5', letters: 'JKL' },
  { digit: '6', letters: 'MNO' },
  { digit: '7', letters: 'PQRS' },
  { digit: '8', letters: 'TUV' },
  { digit: '9', letters: 'WXYZ' },
  { digit: '*', letters: '' },
  { digit: '0', letters: '+' },
  { digit: '#', letters: '' },
]
const dtmfDigits = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#']

// Active Prospect Display Meta
const activeProspectName = computed(() => {
  return state.contact?.full_name || 'Steve Iser'
})

const activeProspectCompany = computed(() => {
  return state.contact?.organization || 'Build Beyond'
})

// Avatar Colors Palette
const avatarColors = [
  '#f59e0b', // Amber
  '#8b5cf6', // Violet
  '#ec4899', // Pink
  '#10b981', // Emerald
  '#3b82f6', // Blue
  '#ef4444', // Red
  '#14b8a6', // Teal
]

function getAvatarColor(name) {
  if (!name) return avatarColors[0]
  let hash = 0
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash)
  }
  return avatarColors[Math.abs(hash) % avatarColors.length]
}

function getInitials(name) {
  if (!name) return 'ST'
  const parts = name.trim().split(/\s+/)
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase()
  }
  return name.slice(0, 2).toUpperCase()
}

// Local Time String
const localTimeString = computed(() => {
  const d = new Date()
  let hours = d.getHours()
  const minutes = String(d.getMinutes()).padStart(2, '0')
  const ampm = hours >= 12 ? 'PM' : 'AM'
  hours = hours % 12 || 12
  return `${hours}:${minutes} ${ampm} (IST)`
})

// Task filter options
const taskFilterOptions = [
  {
    label: 'All Assigned',
    onClick: () => (selectedTaskFilter.value = 'All Assigned'),
  },
  { label: 'To Do', onClick: () => (selectedTaskFilter.value = 'To Do') },
  {
    label: 'In Progress',
    onClick: () => (selectedTaskFilter.value = 'In Progress'),
  },
  { label: 'Pending', onClick: () => (selectedTaskFilter.value = 'Pending') },
  {
    label: 'Follow up',
    onClick: () => (selectedTaskFilter.value = 'Follow up'),
  },
  { label: 'Callback', onClick: () => (selectedTaskFilter.value = 'Callback') },
  {
    label: 'Not Interested',
    onClick: () => (selectedTaskFilter.value = 'Not Interested'),
  },
]

const currentTaskFilterLabel = computed(() => selectedTaskFilter.value)

const filteredTaskNumbers = computed(() => {
  if (selectedTaskFilter.value === 'All Assigned') {
    return taskNumbers.value
  }
  return taskNumbers.value.filter((t) => t.status === selectedTaskFilter.value)
})

function pressKeypad(digit) {
  if (isCallActive.value) {
    sendDigit(digit)
  } else {
    inputNumber.value += digit
  }
}

function backspaceDigit() {
  if (!inputNumber.value) return
  inputNumber.value = inputNumber.value.slice(0, -1)
}

function handleCallButton(e) {
  e?.preventDefault?.()
  e?.stopPropagation?.()
  if (isCallActive.value) return
  if (selectedProvider.value === 'JustCall') {
    let number = inputNumber.value ? inputNumber.value.trim() : ''
    if (!number) {
      toast.error(__('Please enter a phone number to call.'))
      return
    }
    if (!number.startsWith('+')) {
      number = selectedCountry.value.code + number.replace(/^0+/, '')
    }
    startJustCall(number)
    return
  }
  if (!selectedCallerId.value?.number) {
    toast.error(
      __(
        'No authorized Twilio caller ID configured. Please contact your administrator.',
      ),
    )
    return
  }
  let number = inputNumber.value ? inputNumber.value.trim() : ''
  if (!number) {
    toast.error(__('Please enter a phone number to call.'))
    return
  }

  // Prepend country code if not present
  if (!number.startsWith('+')) {
    number = selectedCountry.value.code + number.replace(/^0+/, '')
  }

  initiateCall(number, {
    full_name: activeProspectName.value,
    organization: activeProspectCompany.value,
  })
}

function dialProspect(item, e) {
  e?.preventDefault?.()
  e?.stopPropagation?.()
  const phone = item.mobile_no || item.phone
  if (!phone) {
    toast.error(__('No phone number available for this prospect.'))
    return
  }
  if (selectedProvider.value === 'JustCall') {
    inputNumber.value = phone
    const reference =
      item?.reference_doctype && item?.reference_docname
        ? {
            doctype: item.reference_doctype,
            docname: item.reference_docname,
          }
        : item?.doctype && item?.name
          ? { doctype: item.doctype, docname: item.name }
          : null
    startJustCall(phone, reference)
    return
  }
  if (!selectedCallerId.value?.number) {
    toast.error(
      __(
        'No authorized Twilio caller ID configured. Please contact your administrator.',
      ),
    )
    return
  }
  inputNumber.value = phone
  initiateCall(phone, {
    full_name: item.contact_name,
    organization: item.organization,
    designation: item.designation,
    name: item.name,
  })
}

function focusNotesTextarea() {
  notesTextareaRef.value?.focus?.()
}

let notesTimeout = null
function handleNotesInput() {
  if (notesTimeout) clearTimeout(notesTimeout)
  notesTimeout = setTimeout(() => {
    updateNotes(callNotes.value)
  }, 400)
}

async function startJustCall(toNumber, reference = null) {
  if (!selectedJustCallNumber.value) {
    toast.error(__('Please select an active JustCall business phone number.'))
    return
  }
  const dialerUrl = buildJustCallDialerUrl(toNumber)
  if (!dialerUrl) {
    toast.error(
      __('Please enter a valid phone number (7 to 15 digits) in E.164 format.'),
    )
    return
  }

  // Open the JustCall Slim Dialer popup synchronously inside the user click event
  const popupResult = openJustCallDialerPopup(dialerUrl)
  if (popupResult.blocked) {
    toast.warning(
      __(
        'Browser blocked the JustCall dialer popup. Please allow popups for this site and try again.',
      ),
    )
  }

  try {
    const res = await call('crm.integrations.justcall.api.initiate_call', {
      to_number: toNumber,
      from_number: selectedJustCallNumber.value,
      reference_doctype: reference?.doctype || undefined,
      reference_docname: reference?.docname || undefined,
    })
    if (!res?.ok) {
      try {
        popupResult.popup?.close?.()
      } catch {
        // ignore cross-origin close errors
      }
      toast.error(res?.message || __('JustCall call initiation failed.'))
      return
    }
    if (!popupResult.blocked) {
      toast.success(
        __(
          'JustCall dialer opened. Sign in to JustCall if prompted to place the call.',
        ),
      )
    }
  } catch (err) {
    try {
      popupResult.popup?.close?.()
    } catch {
      // ignore cross-origin close errors
    }
    toast.error(
      err?.messages?.[0] ||
        err?.message ||
        __('Unable to initiate JustCall call.'),
    )
  }
}

async function fetchJustCallNumbers() {
  if (!isJustCallEnabled.value) {
    justCallNumbers.value = []
    return
  }
  try {
    const res = await call(
      'crm.integrations.justcall.api.get_available_numbers',
    )
    justCallNumbers.value = res?.numbers || []
    if (
      !selectedJustCallNumber.value ||
      !justCallNumbers.value.some(
        (n) => n.phone_number === selectedJustCallNumber.value,
      )
    ) {
      selectedJustCallNumber.value =
        res?.default_number || justCallNumbers.value[0]?.phone_number || ''
    }
  } catch {
    justCallNumbers.value = []
  }
}

watch([isJustCallEnabled, justCallNumbersVersion], () => {
  fetchJustCallNumbers()
})

// Fetch authorized Twilio Caller IDs from backend
async function fetchCallerIds() {
  loadingCallerIds.value = true
  callerIdError.value = ''
  try {
    const res = await call('crm.integrations.twilio.api.get_caller_ids')
    const {
      ok,
      callerIds: validatedIds,
      error,
      message,
    } = validateCallerIdsResponse(res)

    if (ok && validatedIds.length > 0) {
      callerIds.value = validatedIds

      // Check if current user has an assigned Twilio number in CRM Telephony Agent
      let preferredNumber = null
      try {
        const agentDoc = await call('frappe.client.get_value', {
          doctype: 'CRM Telephony Agent',
          filters: { user: window.frappe?.session?.user || '' },
          fieldname: 'twilio_number',
        })
        if (agentDoc?.message?.twilio_number) {
          preferredNumber = agentDoc.message.twilio_number
        }
      } catch (e) {
        // ignore
      }

      // Preserve existing selected caller ID if still valid, or match preferred number, or default to first
      const currentSelectedNum = selectedCallerId.value?.number
      const targetNum = currentSelectedNum || preferredNumber
      selectedCallerId.value = selectDefaultCallerId(validatedIds, targetNum)

      if (selectedCallerId.value) {
        setCallerId(selectedCallerId.value.number, selectedCallerId.value.label)
      }
    } else {
      callerIds.value = []
      selectedCallerId.value = null
      callerIdError.value =
        message ||
        error ||
        __('No authorized Twilio caller ID numbers configured.')
      setCallerId('', '')
    }
  } catch (err) {
    console.error('Failed to fetch Twilio caller IDs:', err)
    callerIds.value = []
    selectedCallerId.value = null
    callerIdError.value =
      err?.message || __('Failed to fetch Twilio caller IDs.')
    setCallerId('', '')
  } finally {
    loadingCallerIds.value = false
  }
}

// Fetch assigned tasks with phone numbers
async function fetchTasks() {
  loadingTasks.value = true
  try {
    const res = await call('crm.api.daily_allocation.get_allocated_tasks', {
      user: window.frappe?.session?.user || undefined,
      as_dict: 1,
      limit: 100,
    })

    const rows = Array.isArray(res) ? res : res?.tasks || []
    taskNumbers.value = rows.filter(
      (r) => (r.mobile_no && r.mobile_no.trim()) || (r.phone && r.phone.trim()),
    )
  } catch (err) {
    console.error('Failed to fetch assigned task numbers:', err)
  } finally {
    loadingTasks.value = false
  }
}

onMounted(() => {
  fetchCallerIds()
  fetchJustCallNumbers()
  fetchTasks()
})

onBeforeUnmount(() => {
  if (notesTimeout) clearTimeout(notesTimeout)
})
</script>
