import React, { createContext, useMemo, useState } from "react";

export const TimezoneContext = createContext({
  timezone: "UTC",
  setTimezone: () => {},
  formatDate: (date) => new Date(date).toISOString()
});

export function TimezoneProvider({ children }) {
  const [timezone, setTimezone] = useState("UTC");

  const value = useMemo(
    () => ({
      timezone,
      setTimezone,
      formatDate: (date) =>
        new Intl.DateTimeFormat("en-US", { timeZone: timezone }).format(
          new Date(date)
        )
    }),
    [timezone]
  );

  return <TimezoneContext.Provider value={value}>{children}</TimezoneContext.Provider>;
}
