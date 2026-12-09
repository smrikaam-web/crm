import { describe, it, expect, vi } from 'vitest'
import {
  sanitizeFlowLauncherStorage,
  closeOpenFlowLauncher,
  guardFlowLauncherOnBoot,
  guardFlowLauncherOnRouteChange,
  isFlowLauncherOpen,
} from '@/utils/flowLauncherGuard'

function createMemoryStorage(initial = {}) {
  const store = { ...initial }
  return {
    getItem: (key) => (key in store ? store[key] : null),
    setItem: (key, value) => {
      store[key] = String(value)
    },
  }
}

function createFakeDoc({ docked = false, onToggle } = {}) {
  const attrs = new Set(docked ? ['data-flow-docked'] : [])
  const appended = []
  return {
    documentElement: {
      hasAttribute: (name) => attrs.has(name),
    },
    querySelector: () => null,
    createElement: () => {
      const elAttrs = {}
      return {
        type: '',
        style: {},
        setAttribute: (k, v) => {
          elAttrs[k] = v
        },
        click: () => {
          if ('data-flow-toggle' in elAttrs) {
            attrs.delete('data-flow-docked')
            onToggle?.()
          }
        },
        remove: () => {
          const idx = appended.indexOf(elAttrs)
          if (idx !== -1) appended.splice(idx, 1)
        },
      }
    },
    body: {
      appendChild: (node) => {
        appended.push(node)
      },
    },
  }
}

describe('flowLauncherGuard', () => {
  it('resets persisted open state and /models/new route while keeping width', () => {
    const storage = createMemoryStorage({
      flow_launcher: JSON.stringify({
        open: true,
        width: 480,
        path: '/models/new',
      }),
    })

    const result = sanitizeFlowLauncherStorage(storage)
    expect(result).toEqual({ wasOpen: true, hadModelRoute: true })

    const saved = JSON.parse(storage.getItem('flow_launcher'))
    expect(saved).toEqual({
      open: false,
      width: 480,
      path: '/',
    })
  })

  it('ignores unrelated storage entries and invalid JSON safely', () => {
    const emptyStorage = createMemoryStorage()
    expect(sanitizeFlowLauncherStorage(emptyStorage)).toEqual({
      wasOpen: false,
      hadModelRoute: false,
    })

    const badStorage = createMemoryStorage({ flow_launcher: '{not-json' })
    expect(sanitizeFlowLauncherStorage(badStorage)).toEqual({
      wasOpen: false,
      hadModelRoute: false,
    })
  })

  it('does not trigger toggle when Flow launcher is already closed', () => {
    const onToggle = vi.fn()
    const doc = createFakeDoc({ docked: false, onToggle })

    expect(isFlowLauncherOpen(doc)).toBe(false)
    expect(closeOpenFlowLauncher(doc)).toBe(false)
    expect(onToggle).not.toHaveBeenCalled()
  })

  it('closes an auto-opened Flow launcher on boot via data-flow-toggle', () => {
    const onToggle = vi.fn()
    const doc = createFakeDoc({ docked: true, onToggle })
    const storage = createMemoryStorage({
      flow_launcher: JSON.stringify({ open: true, path: '/models/new' }),
    })

    const result = guardFlowLauncherOnBoot(doc, storage)
    expect(result).toEqual({
      wasOpen: true,
      hadModelRoute: true,
      closed: true,
    })
    expect(onToggle).toHaveBeenCalledTimes(1)
    expect(isFlowLauncherOpen(doc)).toBe(false)
  })

  it('closes stale /models/new drawer when navigating across CRM routes', () => {
    const onToggle = vi.fn()
    const doc = createFakeDoc({ docked: true, onToggle })
    const storage = createMemoryStorage({
      flow_launcher: JSON.stringify({ open: true, path: '/models/new' }),
    })

    expect(guardFlowLauncherOnRouteChange(doc, storage)).toBe(true)
    expect(onToggle).toHaveBeenCalledTimes(1)
    expect(JSON.parse(storage.getItem('flow_launcher'))).toEqual({
      open: false,
      path: '/',
    })
  })

  it('does not close non-model Flow drawer on CRM route navigation', () => {
    const onToggle = vi.fn()
    const doc = createFakeDoc({ docked: true, onToggle })
    const storage = createMemoryStorage({
      flow_launcher: JSON.stringify({ open: true, path: '/' }),
    })

    expect(guardFlowLauncherOnRouteChange(doc, storage)).toBe(false)
    expect(onToggle).not.toHaveBeenCalled()
    expect(isFlowLauncherOpen(doc)).toBe(true)
  })
})
