export const JUSTCALL_DIALER_BASE_URL = 'https://app.justcall.io/dialer'

const POPUP_FEATURES = 'width=385,height=665,location=no,resizable=yes,scrollbars=yes'

/**
 * Normalize a phone number into E.164 format (+<digits>) or return '' if invalid.
 */
export function normalizeE164Phone(phone) {
  const raw = String(phone || '').trim()
  if (!raw) return ''
  let cleaned = raw.replace(/[\s().-]/g, '')
  if (cleaned.startsWith('00') && cleaned.length > 2) {
    cleaned = '+' + cleaned.slice(2)
  }
  if (!/^\+?\d{7,15}$/.test(cleaned)) {
    return ''
  }
  return cleaned.startsWith('+') ? cleaned : `+${cleaned}`
}

/**
 * Build the official JustCall Slim Dialer URL for a valid E.164 phone number.
 */
export function buildJustCallDialerUrl(phone) {
  const normalized = normalizeE164Phone(phone)
  if (!normalized) return ''
  return `${JUSTCALL_DIALER_BASE_URL}?numbers=${encodeURIComponent(normalized)}`
}

/**
 * Open the JustCall Slim Dialer popup synchronously inside a user click gesture.
 * Returns { opened, blocked, popup }.
 */
export function openJustCallDialerPopup(dialerUrl, targetWindow = window) {
  if (!dialerUrl || typeof targetWindow?.open !== 'function') {
    return { opened: false, blocked: true, popup: null }
  }
  try {
    const popup = targetWindow.open(dialerUrl, 'JustCallDialer', POPUP_FEATURES)
    if (!popup || popup.closed || typeof popup.closed === 'undefined') {
      return { opened: false, blocked: true, popup: null }
    }
    popup.focus?.()
    return { opened: true, blocked: false, popup }
  } catch {
    return { opened: false, blocked: true, popup: null }
  }
}
