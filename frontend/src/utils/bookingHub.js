/**
 * Pure helper utilities for Booking Hub source branding and Recent Bookings filtering.
 */

export const RECENT_BOOKINGS_SOURCES = [
  { key: 'smrikaam', label: 'Smrikaam', fallbackId: 'src_smrikaam' },
  { key: 'bitxhift', label: 'BitXhift', fallbackId: 'src_bitxhift' },
  {
    key: 'smrikaam_workforce',
    label: 'Smrikaam Workforce',
    fallbackId: 'src_smrikaam_workforce',
  },
  {
    key: 'smrikaam_workforce_careers',
    label: 'Smrikaam Workforce Careers',
    fallbackId: 'src_smrikaam_workforce_careers',
  },
]

const WORKFORCE_SOURCE_IDS = new Set([
  'src_smrikaam_workforce',
  'src_smrikaam_workforce_careers',
])

export function isWorkforceSource(source) {
  if (!source) return false
  const id = (source.source_id || '').trim().toLowerCase()
  const name = (source.source_name || '').trim().toLowerCase()
  const domain = (source.domain || '').trim().toLowerCase()

  if (WORKFORCE_SOURCE_IDS.has(id)) return true
  if (name.includes('workforce')) return true
  if (domain.includes('smrikaamworkforce.com')) return true
  return false
}

export function getSourceLogoConfig(source) {
  if (isWorkforceSource(source)) {
    return {
      bgClass: 'bg-black text-white',
      letter: 'S',
    }
  }

  const name = (source?.source_name || '').trim().toLowerCase()
  if (name.includes('smrikaam')) {
    return {
      bgClass: 'bg-purple-600 text-white',
      letter: 'S',
    }
  }

  if (name.includes('bitxhift')) {
    return {
      bgClass: 'bg-blue-600 text-white',
      letter: 'X',
    }
  }

  const initial = (source?.source_name || '').trim().charAt(0).toUpperCase()
  return {
    bgClass: 'bg-gray-800 text-white',
    letter: initial || '?',
  }
}

export function getSourceFilterOptions(sources = []) {
  const list = Array.isArray(sources) ? sources : []

  const mapped = RECENT_BOOKINGS_SOURCES.map((entry) => {
    const match = list.find(
      (s) =>
        (s?.source_name || '').trim().toLowerCase() ===
          entry.label.toLowerCase() || s?.source_id === entry.fallbackId,
    )
    return {
      value: match?.source_id || entry.fallbackId,
      label: entry.label,
    }
  })

  return [{ value: 'All', label: 'All Sources' }, ...mapped]
}

export function getSubmissionTypeForSourceFilter(
  selectedSourceFilter,
  sources = [],
) {
  if (!selectedSourceFilter || selectedSourceFilter === 'All') {
    return 'all'
  }

  const list = Array.isArray(sources) ? sources : []
  const match = list.find((s) => s?.source_id === selectedSourceFilter)
  const name = (match?.source_name || '').trim().toLowerCase()

  if (
    selectedSourceFilter === 'src_smrikaam_workforce' ||
    name === 'smrikaam workforce'
  ) {
    return 'Talent Shortlist Enquiry'
  }

  if (
    selectedSourceFilter === 'src_smrikaam_workforce_careers' ||
    name === 'smrikaam workforce careers'
  ) {
    return 'Candidate Application'
  }

  return 'Book a Call'
}

export function formatMonthParam(year, month) {
  const m = String(month + 1).padStart(2, '0')
  return `${year}-${m}`
}

export function shiftMonth(year, month, delta) {
  const d = new Date(year, month + delta, 1)
  return {
    year: d.getFullYear(),
    month: d.getMonth(),
  }
}

export function buildCalendarMonthGrid(
  year,
  month,
  appointmentCountsByDate = {},
  selectedDate = '',
) {
  const firstDayOfMonth = new Date(year, month, 1)
  const startWeekday = firstDayOfMonth.getDay()
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const totalCells = Math.ceil((startWeekday + daysInMonth) / 7) * 7
  const counts = appointmentCountsByDate || {}
  const cells = []

  for (let i = 0; i < totalCells; i++) {
    const cellDate = new Date(year, month, 1 - startWeekday + i)
    const cy = cellDate.getFullYear()
    const cm = String(cellDate.getMonth() + 1).padStart(2, '0')
    const cd = String(cellDate.getDate()).padStart(2, '0')
    const dateStr = `${cy}-${cm}-${cd}`
    const appointmentCount = Number(counts[dateStr] || 0)

    cells.push({
      dateStr,
      day: cellDate.getDate(),
      inCurrentMonth: cellDate.getMonth() === month && cy === year,
      appointmentCount,
      hasAppointments: appointmentCount > 0,
      isSelected: Boolean(selectedDate && dateStr === selectedDate),
    })
  }

  return cells
}

const MONTH_SHORT_NAMES = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
]

export function formatBookingDate(dateStr, dateFormat = 'MMM DD, YYYY') {
  if (!dateStr) return 'Date TBD'
  const clean = String(dateStr).trim().slice(0, 10)
  const match = clean.match(/^(\d{4})-(\d{2})-(\d{2})$/)
  if (!match) return clean

  const [, yyyy, mm, dd] = match
  const monthIdx = parseInt(mm, 10) - 1
  const dayNum = parseInt(dd, 10)

  if (dateFormat === 'YYYY-MM-DD') {
    return `${yyyy}-${mm}-${dd}`
  }
  if (dateFormat === 'DD/MM/YYYY') {
    return `${dd}/${mm}/${yyyy}`
  }
  const monthName = MONTH_SHORT_NAMES[monthIdx] || mm
  return `${monthName} ${dayNum}, ${yyyy}`
}

export function exportBookingsToCsv(bookings = []) {
  const headers = [
    'Reference',
    'Customer Name',
    'Company',
    'Email',
    'Phone',
    'Source',
    'Appointment Date',
    'Appointment Time',
    'Status',
  ]
  const escapeCell = (val) => {
    const str = val == null ? '' : String(val)
    if (/[",\n\r]/.test(str)) {
      return `"${str.replace(/"/g, '""')}"`
    }
    return str
  }

  const rows = (bookings || []).map((b) =>
    [
      b.booking_reference || b.name,
      b.customer_name,
      b.company_name,
      b.email,
      b.phone,
      b.source_name || b.source,
      b.appointment_date,
      b.appointment_time,
      b.booking_status,
    ]
      .map(escapeCell)
      .join(','),
  )

  return [headers.join(','), ...rows].join('\n')
}
