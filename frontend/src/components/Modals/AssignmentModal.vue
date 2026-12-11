<template>
  <Dialog
    v-model:open="show"
    :title="__('Assign To')"
    :size="'xl'"
    @close="() => (assignees = [...oldAssignees])"
  >
    <template #default>
      <Link
        class="form-control"
        value=""
        doctype="User"
        :placeholder="__('John Doe')"
        :filters="{
          name: ['in', users.data.crmUsers?.map((user) => user.name)],
          ignore_user_type: 1,
        }"
        :hideMe="true"
        @change="(option) => addValue(option) && ($refs.input.value = '')"
      >
        <template #target="{ togglePopover }">
          <div
            class="w-full min-h-12 flex flex-wrap items-center gap-1.5 p-1.5 pb-5 rounded-6 bg-surface-gray-2 cursor-text"
            @click.stop="togglePopover"
          >
            <Tooltip
              v-for="assignee in assignees"
              :key="assignee.name"
              :text="assignee.name"
              @click.stop
            >
              <div>
                <div
                  class="flex items-center text-sm text-ink-gray-6 border border-outline-gray-1 bg-surface-base rounded-full hover:bg-surface-base !p-0.5"
                  @click.stop
                >
                  <UserAvatar :user="assignee.name" size="sm" />
                  <div class="ml-1">{{ getUser(assignee.name).full_name }}</div>
                  <Button
                    variant="ghost"
                    class="rounded-full !size-4 m-1"
                    @click.stop="removeValue(assignee.name)"
                  >
                    <template #icon>
                      <span
                        class="lucide-x h-3 w-3 text-ink-gray-6"
                        aria-hidden="true"
                      />
                    </template>
                  </Button>
                </div>
              </div>
            </Tooltip>
          </div>
        </template>
        <template #item-prefix="{ option }">
          <UserAvatar class="mr-2" :user="option.value" size="sm" />
        </template>
        <template #item-label="{ option }">
          <Tooltip :text="option.value">
            <div class="cursor-pointer text-ink-gray-9">
              {{ getUser(option.value).full_name }}
            </div>
          </Tooltip>
        </template>
      </Link>
      <!-- Processing Status Banner -->
      <div
        v-if="loading"
        class="mt-3 flex items-center gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-2 px-3 py-2 text-xs font-medium text-ink-gray-7"
      >
        <span
          class="inline-block size-3.5 animate-spin rounded-full border-2 border-ink-gray-4 border-t-ink-gray-8"
        />
        <span>{{ processingMessage }}</span>
      </div>
    </template>
    <template #actions>
      <div class="flex justify-between items-center gap-2">
        <div><ErrorMessage :message="__(error)" /></div>
        <div class="flex items-center justify-end gap-2">
          <Button
            variant="subtle"
            :label="__('Cancel')"
            :disabled="loading"
            @click="
              () => {
                assignees = [...oldAssignees]
                show = false
              }
            "
          />
          <Button
            variant="solid"
            :label="loading ? __('Assigning...') : __('Update')"
            :loading="loading"
            :disabled="loading"
            @click="updateAssignees()"
          />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import UserAvatar from '@/components/UserAvatar.vue'
import Link from '@/components/Controls/Link.vue'
import { usersStore } from '@/stores/users'
import { useTelemetry } from '@framework/ui/telemetry'
import { Tooltip, call, toast } from 'frappe-ui'
import { computed, ref, onMounted } from 'vue'

const props = defineProps({
  doc: { type: Object, default: null },
  docs: { type: Set, default: () => new Set() },
  doctype: { type: String, default: '' },
})

const emit = defineEmits(['reload'])

const show = defineModel({ type: Boolean })
const assignees = defineModel('assignees', { type: Array, default: () => [] })
const oldAssignees = ref([])

const error = ref('')
const loading = ref(false)

const { users, getUser } = usersStore()
const { capture } = useTelemetry()

const doctypeLabel = computed(() => {
  const map = {
    Contact: 'contact',
    'CRM Lead': 'lead',
    'CRM Deal': 'deal',
    'CRM Task': 'task',
  }
  return map[props.doctype] || 'record'
})

const processingMessage = computed(() => {
  const count = props.docs?.size || (props.doc?.name ? 1 : 0)
  const noun = count === 1 ? doctypeLabel.value : `${doctypeLabel.value}s`
  return __('Assigning {0} {1}...', [count, noun])
})

const removeValue = (value) => {
  assignees.value = assignees.value.filter(
    (assignee) => assignee.name !== value,
  )
}

const addValue = (value) => {
  error.value = ''
  let obj = {
    name: value,
    image: getUser(value).user_image,
    label: getUser(value).full_name,
  }
  if (!assignees.value.find((assignee) => assignee.name === value)) {
    assignees.value.push(obj)
  }
}

async function updateAssignees() {
  if (loading.value) return
  error.value = ''

  const removedAssignees = oldAssignees.value
    .filter(
      (assignee) => !assignees.value.find((a) => a.name === assignee.name),
    )
    .map((assignee) => assignee.name)

  const addedAssignees = assignees.value
    .filter(
      (assignee) => !oldAssignees.value.find((a) => a.name === assignee.name),
    )
    .map((assignee) => assignee.name)

  const affectedNames = props.docs?.size
    ? Array.from(props.docs)
    : props.doc?.name
      ? [props.doc.name]
      : []

  if (!removedAssignees.length && !addedAssignees.length) {
    show.value = false
    return
  }

  loading.value = true
  try {
    if (removedAssignees.length && props.doc?.name) {
      await call('crm.api.doc.remove_assignments', {
        doctype: props.doctype,
        name: props.doc.name,
        assignees: JSON.stringify(removedAssignees),
      })
    }

    if (addedAssignees.length) {
      if (props.docs?.size) {
        capture('bulk_assign_to', { doctype: props.doctype })
        const requestId = `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`
        const res = await call('crm.api.doc.bulk_assign_documents', {
          doctype: props.doctype,
          names: JSON.stringify(affectedNames),
          assign_to: JSON.stringify(addedAssignees),
          request_id: requestId,
          re_assign: true,
        })

        const assignedCount = res?.assigned || 0
        const skippedCount = res?.skipped || 0
        const failedCount = res?.failed || 0
        const targetNames = (res?.assigned_to_names || []).join(', ')
        const noun =
          affectedNames.length === 1
            ? doctypeLabel.value
            : `${doctypeLabel.value}s`

        if (failedCount > 0) {
          toast.warning(
            __('{0} {1} assigned successfully. {2} failed.', [
              assignedCount,
              noun,
              failedCount,
            ]),
          )
        } else if (assignedCount > 0) {
          toast.success(
            __('{0} {1} successfully assigned to {2}.', [
              assignedCount,
              noun,
              targetNames || addedAssignees.join(', '),
            ]),
          )
        } else if (skippedCount > 0) {
          toast.info(
            __('{0} {1} already assigned to {2}.', [
              skippedCount,
              noun,
              targetNames || addedAssignees.join(', '),
            ]),
          )
        }

        emit('reload', affectedNames)
      } else {
        capture('assign_to', { doctype: props.doctype })
        await call('frappe.desk.form.assign_to.add', {
          doctype: props.doctype,
          name: props.doc.name,
          assign_to: addedAssignees,
        })
        emit('reload', affectedNames)
      }
    } else if (removedAssignees.length) {
      emit('reload', affectedNames)
    }

    show.value = false
  } catch (err) {
    error.value =
      err?.messages?.[0] || err?.message || __('Failed to update assignees.')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  oldAssignees.value = [...assignees.value]
})
</script>
