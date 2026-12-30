/** As-of dates are stored at midnight UTC, so a local timezone would show the previous day. */
export const formatAsOfDate = (value?: Date | string): string =>
  value
    ? new Intl.DateTimeFormat('en-US', {
        day: 'numeric',
        month: 'short',
        timeZone: 'UTC',
        year: 'numeric',
      }).format(new Date(value))
    : '-';
