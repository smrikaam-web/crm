import { defineStore } from 'pinia'
import { createResource, toast } from 'frappe-ui'
import { computed, ref } from 'vue'
import { usersStore } from '@/stores/users'
import {
  filterUnreadNotifications,
  filterReadNotifications,
  filterNotificationsForUser,
  calculateUnreadCount,
} from '@/utils/notificationHelpers.js'

export const visible = ref(false)

export const notifications = createResource({
  url: 'crm.api.notifications.get_notifications',
  initialData: [],
  auto: true,
})

function visibleNotifications() {
  const { isBookingHubOnly } = usersStore()
  return filterNotificationsForUser(notifications.data || [], {
    bookingHubOnly: isBookingHubOnly(),
  })
}

export const unreadNotifications = computed(() => {
  return filterUnreadNotifications(visibleNotifications())
})

export const readNotifications = computed(() => {
  return filterReadNotifications(visibleNotifications())
})

export const allNotifications = computed(() => {
  return visibleNotifications()
})

export const unreadNotificationsCount = computed(() => {
  return calculateUnreadCount(visibleNotifications())
})

export const isMarkingAllAsRead = ref(false)

export const notificationsStore = defineStore('crm-notifications', () => {
  const mark_as_read = createResource({
    url: 'crm.api.notifications.mark_as_read',
    onSuccess: () => {
      mark_as_read.params = {}
      notifications.reload()
    },
  })

  function toggle() {
    visible.value = !visible.value
  }

  function open() {
    visible.value = true
  }

  function close() {
    visible.value = false
  }

  async function markAllAsRead() {
    if (isMarkingAllAsRead.value) return
    if (!unreadNotifications.value.length) return

    isMarkingAllAsRead.value = true

    // Optimistically mark all notifications in local state as read
    const prevStates = (notifications.data || []).map((n) => ({
      name: n.name,
      read: n.read,
    }))

    if (notifications.data) {
      notifications.data.forEach((n) => {
        n.read = true
      })
    }

    try {
      await mark_as_read.submit({
        notification_name: null,
        doc: null,
      })
      toast.success(__('All notifications marked as read'))
    } catch (err) {
      // Rollback on error
      if (notifications.data) {
        notifications.data.forEach((n) => {
          const prev = prevStates.find((p) => p.name === n.name)
          if (prev) n.read = prev.read
        })
      }
      toast.error(__('Failed to mark notifications as read'))
    } finally {
      isMarkingAllAsRead.value = false
      notifications.reload()
    }
  }

  async function markNotificationAsRead(notification) {
    if (!notification || notification.read) return

    // Optimistic update
    notification.read = true

    try {
      await mark_as_read.submit({
        notification_name: notification.name || null,
        doc: notification.comment || notification.notification_type_doc || null,
      })
    } catch {
      notification.read = false
    } finally {
      notifications.reload()
    }
  }

  function mark_doc_as_read(doc) {
    mark_as_read.params = { doc: doc }
    mark_as_read.reload()
    close()
  }

  return {
    allNotifications,
    unreadNotifications,
    readNotifications,
    unreadNotificationsCount,
    isMarkingAllAsRead,
    mark_as_read,
    mark_doc_as_read,
    markAllAsRead,
    markNotificationAsRead,
    toggle,
    open,
    close,
  }
})
