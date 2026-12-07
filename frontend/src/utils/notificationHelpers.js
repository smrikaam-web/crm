import { formatCompactNumber } from '@/utils/numberFormat.js'

const BOOKING_HUB_NOTIFICATION_ROUTES = new Set([
  'BookingDetail',
  'CandidateApplicationDetail',
])
const BOOKING_HUB_NOTIFICATION_REF_DOCTYPES = new Set([
  'booking',
  'candidate_application',
  'Website Booking',
  'Candidate Application',
])

export function isBookingHubNotification(notification) {
  if (!notification) return false
  return (
    BOOKING_HUB_NOTIFICATION_ROUTES.has(notification.route_name) ||
    BOOKING_HUB_NOTIFICATION_REF_DOCTYPES.has(notification.reference_doctype)
  )
}

export function filterNotificationsForUser(
  list = [],
  { bookingHubOnly = false } = {},
) {
  const items = list || []
  if (!bookingHubOnly) return items
  return items.filter(isBookingHubNotification)
}

export function filterUnreadNotifications(list = []) {
  return (list || []).filter((n) => !n.read)
}

export function filterReadNotifications(list = []) {
  return (list || []).filter((n) => Boolean(n.read))
}

export function calculateUnreadCount(list = []) {
  const count = filterUnreadNotifications(list).length
  return count ? formatCompactNumber(count) : 0
}

export function optimisticMarkAllAsRead(list = []) {
  return (list || []).map((n) => ({ ...n, read: true }))
}

export function optimisticMarkAsRead(list = [], notificationName) {
  return (list || []).map((n) => {
    if (n.name === notificationName) {
      return { ...n, read: true }
    }
    return n
  })
}
