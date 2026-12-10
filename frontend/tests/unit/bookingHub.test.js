import { describe, expect, it } from 'vitest'
import {
  buildCalendarMonthGrid,
  exportBookingsToCsv,
  formatBookingDate,
  formatMonthParam,
  getSourceFilterOptions,
  getSourceLogoConfig,
  getSubmissionTypeForSourceFilter,
  isWorkforceSource,
  shiftMonth,
} from '@/utils/bookingHub'

describe('bookingHub utils', () => {
  describe('Workforce source branding', () => {
    it('uses black background and white S for Smrikaam Workforce and Smrikaam Workforce Careers', () => {
      const workforce = {
        source_id: 'src_smrikaam_workforce',
        source_name: 'Smrikaam Workforce',
        domain: 'smrikaamworkforce.com',
      }
      const careers = {
        source_id: 'src_smrikaam_workforce_careers',
        source_name: 'Smrikaam Workforce Careers',
        domain: 'careers.smrikaamworkforce.com',
      }

      expect(isWorkforceSource(workforce)).toBe(true)
      expect(isWorkforceSource(careers)).toBe(true)

      expect(getSourceLogoConfig(workforce)).toEqual({
        bgClass: 'bg-black text-white',
        letter: 'S',
      })
      expect(getSourceLogoConfig(careers)).toEqual({
        bgClass: 'bg-black text-white',
        letter: 'S',
      })
    })

    it('keeps Smrikaam violet and BitXhift blue', () => {
      const smrikaam = {
        source_id: 'src_smrikaam',
        source_name: 'Smrikaam',
        domain: 'smrikaam.com',
      }
      const bitxhift = {
        source_id: 'src_bitxhift',
        source_name: 'BitXhift',
        domain: 'bitxhift.com',
      }

      expect(isWorkforceSource(smrikaam)).toBe(false)
      expect(isWorkforceSource(bitxhift)).toBe(false)

      expect(getSourceLogoConfig(smrikaam)).toEqual({
        bgClass: 'bg-purple-600 text-white',
        letter: 'S',
      })
      expect(getSourceLogoConfig(bitxhift)).toEqual({
        bgClass: 'bg-blue-600 text-white',
        letter: 'X',
      })
    })
  })

  describe('Recent Bookings source filter options', () => {
    it('returns the exact 5 options in order when sources are loaded', () => {
      const sources = [
        { source_id: 'src_smrikaam', source_name: 'Smrikaam' },
        { source_id: 'src_bitxhift', source_name: 'BitXhift' },
        {
          source_id: 'src_talento_partner_portal_7def62',
          source_name: 'Smrikaam Workforce Careers',
        },
        {
          source_id: 'src_smrikaam_workforce',
          source_name: 'Smrikaam Workforce',
        },
      ]

      const options = getSourceFilterOptions(sources)

      expect(options.map((o) => o.label)).toEqual([
        'All Sources',
        'Smrikaam',
        'BitXhift',
        'Smrikaam Workforce',
        'Smrikaam Workforce Careers',
      ])
      expect(options).toEqual([
        { value: 'All', label: 'All Sources' },
        { value: 'src_smrikaam', label: 'Smrikaam' },
        { value: 'src_bitxhift', label: 'BitXhift' },
        { value: 'src_smrikaam_workforce', label: 'Smrikaam Workforce' },
        {
          value: 'src_talento_partner_portal_7def62',
          label: 'Smrikaam Workforce Careers',
        },
      ])
    })

    it('returns all 5 options with fallback IDs before sources load', () => {
      const options = getSourceFilterOptions([])

      expect(options.map((o) => o.label)).toEqual([
        'All Sources',
        'Smrikaam',
        'BitXhift',
        'Smrikaam Workforce',
        'Smrikaam Workforce Careers',
      ])
      expect(options[3].value).toBe('src_smrikaam_workforce')
      expect(options[4].value).toBe('src_smrikaam_workforce_careers')
    })

    it('maps each source filter to the right submission_type', () => {
      const sources = [
        { source_id: 'src_smrikaam', source_name: 'Smrikaam' },
        { source_id: 'src_bitxhift', source_name: 'BitXhift' },
        {
          source_id: 'src_smrikaam_workforce',
          source_name: 'Smrikaam Workforce',
        },
        {
          source_id: 'src_talento_partner_portal_7def62',
          source_name: 'Smrikaam Workforce Careers',
        },
      ]

      expect(getSubmissionTypeForSourceFilter('All', sources)).toBe('all')
      expect(getSubmissionTypeForSourceFilter('src_smrikaam', sources)).toBe(
        'Book a Call',
      )
      expect(getSubmissionTypeForSourceFilter('src_bitxhift', sources)).toBe(
        'Book a Call',
      )
      expect(
        getSubmissionTypeForSourceFilter('src_smrikaam_workforce', sources),
      ).toBe('Talent Shortlist Enquiry')
      expect(
        getSubmissionTypeForSourceFilter(
          'src_talento_partner_portal_7def62',
          sources,
        ),
      ).toBe('Candidate Application')
      expect(
        getSubmissionTypeForSourceFilter(
          'src_smrikaam_workforce_careers',
          sources,
        ),
      ).toBe('Candidate Application')
    })
  })

  describe('Booking Hub Calendar & Formatting', () => {
    it('marks dates with 1+ appointments with hasAppointments=true and leaves empty dates false', () => {
      const cells = buildCalendarMonthGrid(
        2026,
        11, // December (0-indexed)
        { '2026-12-11': 3, '2026-12-12': 1 },
        '2026-12-11',
      )

      const dec11 = cells.find((c) => c.dateStr === '2026-12-11')
      const dec12 = cells.find((c) => c.dateStr === '2026-12-12')
      const dec13 = cells.find((c) => c.dateStr === '2026-12-13')

      expect(dec11).toMatchObject({
        day: 11,
        inCurrentMonth: true,
        appointmentCount: 3,
        hasAppointments: true,
        isSelected: true,
      })
      expect(dec12).toMatchObject({
        day: 12,
        inCurrentMonth: true,
        appointmentCount: 1,
        hasAppointments: true,
        isSelected: false,
      })
      expect(dec13).toMatchObject({
        day: 13,
        inCurrentMonth: true,
        appointmentCount: 0,
        hasAppointments: false,
        isSelected: false,
      })
    })

    it('navigates months across year boundaries cleanly', () => {
      expect(formatMonthParam(2026, 11)).toBe('2026-12')
      expect(shiftMonth(2026, 11, 1)).toEqual({ year: 2027, month: 0 })
      expect(shiftMonth(2026, 0, -1)).toEqual({ year: 2025, month: 11 })
    })

    it('formats booking dates and exports CSV safely', () => {
      expect(formatBookingDate('2026-12-12', 'MMM DD, YYYY')).toBe(
        'Dec 12, 2026',
      )
      expect(formatBookingDate('2026-12-12', 'YYYY-MM-DD')).toBe('2026-12-12')
      expect(formatBookingDate('2026-12-12', 'DD/MM/YYYY')).toBe('12/12/2026')

      const csv = exportBookingsToCsv([
        {
          booking_reference: 'BK-1',
          customer_name: 'Sam Walker',
          company_name: 'Smrikaam, Inc',
          email: 'sam@example.com',
          phone: '+123',
          source_name: 'Smrikaam',
          appointment_date: '2026-12-12',
          appointment_time: '10:00 AM',
          booking_status: 'Confirmed',
        },
      ])
      expect(csv).toContain('Reference,Customer Name,Company,Email')
      expect(csv).toContain('"Smrikaam, Inc"')
    })
  })
})
