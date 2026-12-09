const FLOW_LAUNCHER_STORAGE_KEY = 'flow_launcher'

function getFlowLauncherElement(doc) {
  return doc?.querySelector?.('flow-launcher') || null
}

export function isFlowLauncherOpen(doc = globalThis.document) {
  if (!doc) return false
  if (doc.documentElement?.hasAttribute?.('data-flow-docked')) {
    return true
  }
  const el = getFlowLauncherElement(doc)
  const panel = el?.shadowRoot?.querySelector?.('.panel')
  return Boolean(panel && !panel.inert)
}

export function getFlowLauncherRoute(storage = globalThis.localStorage) {
  if (!storage) return null
  try {
    const raw = storage.getItem(FLOW_LAUNCHER_STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    return typeof parsed?.path === 'string' ? parsed.path : null
  } catch {
    return null
  }
}

export function sanitizeFlowLauncherStorage(storage = globalThis.localStorage) {
  if (!storage) return { wasOpen: false, hadModelRoute: false }
  try {
    const raw = storage.getItem(FLOW_LAUNCHER_STORAGE_KEY)
    if (!raw) return { wasOpen: false, hadModelRoute: false }

    const state = JSON.parse(raw)
    if (!state || typeof state !== 'object') {
      return { wasOpen: false, hadModelRoute: false }
    }

    const wasOpen = Boolean(state.open)
    const hadModelRoute =
      typeof state.path === 'string' && state.path.startsWith('/models/')

    if (!wasOpen && !hadModelRoute) {
      return { wasOpen: false, hadModelRoute: false }
    }

    const nextState = {
      ...state,
      open: false,
      ...(state.path?.startsWith?.('/models/new') ? { path: '/' } : {}),
    }
    storage.setItem(FLOW_LAUNCHER_STORAGE_KEY, JSON.stringify(nextState))
    return { wasOpen, hadModelRoute }
  } catch {
    return { wasOpen: false, hadModelRoute: false }
  }
}

export function closeOpenFlowLauncher(doc = globalThis.document) {
  if (!doc?.body || !isFlowLauncherOpen(doc)) {
    return false
  }

  const toggleTrigger = doc.createElement('button')
  toggleTrigger.type = 'button'
  toggleTrigger.setAttribute('data-flow-toggle', '')
  toggleTrigger.setAttribute('aria-hidden', 'true')
  toggleTrigger.style.display = 'none'
  doc.body.appendChild(toggleTrigger)
  try {
    toggleTrigger.click()
  } finally {
    toggleTrigger.remove()
  }
  return true
}

export function guardFlowLauncherOnBoot(
  doc = globalThis.document,
  storage = globalThis.localStorage,
) {
  const result = sanitizeFlowLauncherStorage(storage)
  const closed = closeOpenFlowLauncher(doc)
  return { ...result, closed }
}

export function guardFlowLauncherOnRouteChange(
  doc = globalThis.document,
  storage = globalThis.localStorage,
) {
  const path = getFlowLauncherRoute(storage)
  if (!isFlowLauncherOpen(doc)) {
    if (path?.startsWith('/models/new')) {
      sanitizeFlowLauncherStorage(storage)
    }
    return false
  }

  if (path?.startsWith('/models/')) {
    const closed = closeOpenFlowLauncher(doc)
    sanitizeFlowLauncherStorage(storage)
    return closed
  }
  return false
}
