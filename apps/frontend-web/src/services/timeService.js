export function getUserTimezone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

export function formatLocalDateTime(timestamp) {
  if (timestamp === null || timestamp === undefined || timestamp === "") {
    return "";
  }

  let normalized = timestamp;

  if (
    typeof timestamp === "string" &&
    /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(timestamp) &&
    !/[Z+-]\d{2}:?\d{2}$|Z$/i.test(timestamp)
  ) {
    normalized = timestamp.replace(" ", "T") + "Z";
  }

  const date = new Date(normalized);

  if (Number.isNaN(date.getTime())) {
    return "";
  }

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}
