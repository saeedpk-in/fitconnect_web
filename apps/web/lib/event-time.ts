import { dayOf } from "./data";

export function eventTime(day: string, timezone: string, now = new Date()) {
  const today = dayOf(now, timezone);
  if (day > today) return undefined;
  if (day === today) return null;

  // Use local noon for past dates so ordinary clocks changing at midnight do not affect the entry.
  const desired = Date.parse(`${day}T12:00:00Z`);
  const formatter = new Intl.DateTimeFormat("en", {
    timeZone: timezone,
    timeZoneName: "longOffset",
  });
  const offsetAt = (timestamp: number) => {
    const offset = formatter.formatToParts(timestamp).find((part) => part.type === "timeZoneName");
    const match = /^GMT([+-])(\d{2}):(\d{2})$/.exec(offset?.value ?? "");
    if (!match) return 0;
    return (match[1] === "-" ? -1 : 1) * (Number(match[2]) * 60 + Number(match[3])) * 60000;
  };
  const estimate = desired - offsetAt(desired);
  const corrected = new Date(desired - offsetAt(estimate));
  return dayOf(corrected, timezone) === day ? corrected.toISOString() : undefined;
}
