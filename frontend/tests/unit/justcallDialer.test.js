import { describe, expect, it, vi } from 'vitest'
import {
  buildJustCallDialerUrl,
  normalizeE164Phone,
  openJustCallDialerPopup,
} from '@/utils/justcallDialer'

describe('justcallDialer', () => {
  it('normalizes valid phone numbers to E.164', () => {
    expect(normalizeE164Phone('+1 (779) 382-2391')).toBe('+17793822391')
    expect(normalizeE164Phone('0017793822391')).toBe('+17793822391')
    expect(normalizeE164Phone('17793822391')).toBe('+17793822391')
  })

  it('rejects invalid phone numbers', () => {
    expect(normalizeE164Phone('')).toBe('')
    expect(normalizeE164Phone('abc')).toBe('')
    expect(normalizeE164Phone('12345')).toBe('')
    expect(normalizeE164Phone('+1234567890123456')).toBe('')
    expect(buildJustCallDialerUrl('invalid')).toBe('')
  })

  it('builds properly URL-encoded JustCall Slim Dialer URLs', () => {
    expect(buildJustCallDialerUrl('+1 779-382-2391')).toBe(
      'https://app.justcall.io/dialer?numbers=%2B17793822391',
    )
    expect(buildJustCallDialerUrl('+91 98765 43210')).toBe(
      'https://app.justcall.io/dialer?numbers=%2B919876543210',
    )
  })

  it('opens the JustCall popup synchronously when allowed', () => {
    const mockPopup = { closed: false, focus: vi.fn() }
    const mockWindow = { open: vi.fn(() => mockPopup) }
    const url = buildJustCallDialerUrl('+17793822391')

    const result = openJustCallDialerPopup(url, mockWindow)
    expect(result.opened).toBe(true)
    expect(result.blocked).toBe(false)
    expect(result.popup).toBe(mockPopup)
    expect(mockWindow.open).toHaveBeenCalledWith(
      url,
      'JustCallDialer',
      'width=385,height=665,location=no,resizable=yes,scrollbars=yes',
    )
    expect(mockPopup.focus).toHaveBeenCalled()
  })

  it('detects blocked popups cleanly', () => {
    const mockWindow = { open: vi.fn(() => null) }
    const url = buildJustCallDialerUrl('+17793822391')

    const result = openJustCallDialerPopup(url, mockWindow)
    expect(result.opened).toBe(false)
    expect(result.blocked).toBe(true)
    expect(result.popup).toBeNull()
  })

  it('handles closed or throwing popup windows as blocked', () => {
    const closedWindow = { open: vi.fn(() => ({ closed: true })) }
    expect(
      openJustCallDialerPopup(buildJustCallDialerUrl('+17793822391'), closedWindow)
        .blocked,
    ).toBe(true)

    const throwingWindow = {
      open: vi.fn(() => {
        throw new Error('blocked')
      }),
    }
    expect(
      openJustCallDialerPopup(
        buildJustCallDialerUrl('+17793822391'),
        throwingWindow,
      ).blocked,
    ).toBe(true)
  })
})
