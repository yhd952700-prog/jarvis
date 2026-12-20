// Calendar lazy chunk: FullCalendar (daygrid/list) is the heaviest
// exclusive dependency of the secondary surfaces and routines are
// opened rarely, so it ships separately from secondary-islands.js
// and loads only when the calendar first renders.
export { renderCalendarIsland } from "./calendar-island";
