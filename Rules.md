# Scheduling Rules — RosterFlow

Reference for the roster generation engine: what the engine **must** do (hard
rules) and what it should **try** to do (soft rules). All data referenced here
comes from the models in `roster/models.py`.

## How to read this document

- **Hard rules** are filters. A candidate that breaks one is not eligible,
  no matter how good the alternative looks. A roster that breaks one is invalid
  and must not be published.
- **Soft rules** only rank or break ties between candidates that already
  passed every hard rule. They never make an employee eligible or
  ineligible.
- Evaluate rules in this order: (1) filter candidates with hard rules,
  (2) choose between the remaining candidates with soft rules, and (3) write
  the assignment.
- Rules are grouped by **Client**, **Company**, and **Employee** scope.

## 1. Hard Rules

### Client

- **HC-1 · Ownership:** The client and the process being staffed must belong to
  the roster's company.
- **HC-2 · Active only:** Only clients with `is_active = true` are staffed.
- **HC-3 · Process eligibility:** Nobody is assigned to a process that is not
  configured for this client. Process-specific requirements (for example, a
  voice-only role requirement) must be met.
- **HC-4 · Operating date:** The date must be an operating day for the client:
  - The weekday is present in the operating rule's `operating_weekdays`.
  - Sunday is allowed only when `sunday_operational` is true.
  - A public holiday is allowed only when `public_holiday_operational` is true.
- **HC-5 · Shift window:** A shift must start and end inside the process's
  `shift_start_time`–`shift_end_time` operating window.
- **HC-6 · Public holidays and operating conditions:** Client
  `public_holidays` and process-specific operating conditions are respected
  exactly as configured.
- **HC-7 · Minimum staffing:** `staffing_requirements.min_staff_per_day` and
  `min_staff_per_process` must be satisfied for every operating date. Minimum
  staffing takes priority over optional employee preferences.
- **HC-8 · Coverage integrity:** Every operating date in the period must be
  staffed to at least its minimum. A date that cannot be covered is reported as
  unfilled, not silently skipped.

### Company

- **HC-1 · Period:** A roster covers exactly one company, year, and month. Only
  that company's employees and clients may appear in it.
- **HC-2 · Active only:** An inactive company cannot generate or publish
  rosters.
- **HC-3 · Company eligibility:** Company-level role and qualification rules
  decide which employees may work which process. The engine may not bypass
  them.
- **HC-4 · Company calendar and leave data:** Company-approved leave and
  company-declared non-working days are authoritative. The engine treats them
  as unavailable before any soft scoring.
- **HC-5 · Company working limits:** Company-wide caps (maximum hours per day
  or week, minimum rest between shifts) apply to every client and cannot be
  relaxed for one client's staffing needs.
- **HC-6 · Consistency of operating rules:** The rule used for a client and
  process must be the active `OperatingRule` for that company and client. Rules
  from another company or an inactive rule are ignored.
- **HC-7 · No double-booking:** The same employee can never be double-booked
  across clients, processes, or pods. All client minimums for a date must be
  met from the company's available employees without exceeding HC-5 limits.
- **HC-8 · Roster integrity:** There is one roster per company, year, and month
  (unique database rule). Its status must be `draft` while editing and
  `published` only after every hard rule passes.

### Employee

- **HC-1 · Ownership:** The employee must belong to the same company as the
  roster.
- **HC-2 · Active only:** `employment_status` must be `active` or `probation`.
  Employees who are `on_leave`, `resigned`, or `terminated` are never
  scheduled.
- **HC-3 · Eligibility:** The employee must be eligible for the assigned client
  and process. The process must exist in the client's `processes`, and the
  employee's `role` and `current_process` must qualify for it.
- **HC-4 · Availability and approved leave:** The employee must be available on
  the date (inside `available_from`–`available_to` for the shift), and
  **approved leave is always respected**. Leave overrides every preference
  and is never traded away for a better score.
- **HC-5 · Mandatory rest and working limits:** The employee gets at least one
  full rest day in every rolling seven-day window (mandatory weekly rest, which
  is **not** a preferred off day). They cannot exceed
  `OperatingRule.max_consecutive_working_days`, and shifts must stay inside
  the company's minimum and maximum working-hour limits.
- **HC-6 · No closed-day assignments:** An employee is never scheduled for a
  client on a date that is closed for that client.
- **HC-7 · Single assignment per day:** An employee receives at most one
  assignment per date and never two overlapping shifts. Each employee counts
  once towards staffing.
- **HC-8 · Period integrity:** An employee appears in the roster only for
  dates inside the roster's month, with no duplicate day entries.

## 2. Soft Rules

### Client

- **SC-1 · Preferred coverage shape:** Keep staffing near the requested level
  on days the client considers busier, when staff are available.
- **SC-2 · Process preference:** Prefer the process's configured shift window
  when choosing between otherwise equal candidates.
- **SC-3:** No client-specific soft rule is defined.
- **SC-4:** No client-specific soft rule is defined.
- **SC-5 · Continuity of existing assignments:** Prefer employees already
  working for this client, and prefer employees with relevant experience on
  this process.
- **SC-6 · Staffing above minimum:** Add a buffer above the minimum when extra
  eligible employees exist, without breaking working-hour limits.
- **SC-7 · Client staffing preferences:** Honour client-specific preferences
  (for example, a named lead per process) where staffing allows.

### Company

- **SC-1 · Coverage comfort:** Avoid rosters that only just meet minimums
  everywhere when spare capacity exists.
- **SC-2 · Shift consistency:** Keep shift patterns stable across the month so
  employees are not moved between windows unnecessarily.
- **SC-3 · Fair workload distribution:** Balance total assignments across all
  employees of the company.
- **SC-4 · Rest spread:** Distribute rest days so no pod or client is left thin
  on the same days.
- **SC-5 · Minimal disruption:** Change as little as possible compared with
  the previous published roster and keep pods together where practical.
- **SC-6 · Balanced pods:** Share assignments evenly across pods rather than
  loading one pod.
- **SC-7 · Fair share of weekends and holidays:** Spread unavoidable weekend
  and public-holiday shifts evenly, and keep unnecessary schedule changes to a
  minimum.

### Employee

- **SC-1 · Preferred weekly off:** Place the employee's `weekly_off_day` on
  their off day when coverage allows. This is a preference; the mandatory rest
  day required by HC-5 must exist even when the preferred day cannot be given.
- **SC-2 · Preferred working days:** Prefer dates and shift windows the
  employee is available for and has indicated a preference for (for example,
  day shift over night shift).
- **SC-3 · Reasonable workload:** Aim for a similar number of working days and
  shifts per employee within the month.
- **SC-4 · Consecutive days:** Avoid long runs of consecutive working days
  beyond what HC-5 requires, inserting breaks where the roster allows.
- **SC-5 · Assignment continuity:** Keep employees on the client and process
  they are currently assigned to (`current_client`, `current_process`) so they
  are not shuffled each month.
- **SC-6 · Experience fit:** Prefer employees with more tenure in the
  role/process when candidates are otherwise equal.
- **SC-7 · Preference satisfaction:** Minimise the number of the employee's
  stated preferences that are ignored this month, and document which ones were
  dropped and why.

## Precedence rules

1. **Hard before soft, always.** Hard rules build the candidate pool;
   soft rules only choose inside it. A soft score never overrides
   HC-1–HC-8.
2. **Approved leave beats every preference.** No weighted score may schedule an
   employee who is on approved leave.
3. **Mandatory rest is not a preferred off day.** HC-5 guarantees at least one
   rest day per seven-day window; SC-1 only decides *which* day is preferred.
   If the preferred day is unavailable, a different rest day is used and the
   preference is recorded as unmet.
4. **Client minimum staffing outranks optional employee preference.** If
   satisfying a preferred off day would drop the client below
   `min_staff_per_day`, the preference is dropped.
5. **Unfillable is an error, not a silent compromise.** When a date cannot be
   staffed without breaking a hard rule, mark the slot unfilled and keep
   the roster in `draft`; never publish a roster that breaks HC-7.
6. **Deterministic tie-breaking.** When soft scores tie, break ties by employee
   code and date order so repeated runs produce the same roster.

## Where each rule reads its data

- **Employee:** `employment_status`, `role`, `pod`, `current_client`,
  `current_process`, `weekly_off_day`, `available_from`, `available_to`,
  `date_of_joining`.
- **Client:** `is_active`, `processes`, `public_holidays`,
  `staffing_requirements` (`min_staff_per_day`, `min_staff_per_process`).
- **OperatingRule:** `operating_weekdays`, `sunday_operational`,
  `public_holiday_operational`, `min_staff_per_day`, `shift_start_time`,
  `shift_end_time`, `max_consecutive_working_days`, `is_active`.
- **Roster:** `company`, `year`, `month`, `status`, `assignments` (JSON keyed by
  employee UUID, with a `days` object per day of month), `metadata`.
- **EmployeeHistory / ClientHistory:** used for continuity and audit: previous
  assignments, pod or role changes, and feedback recorded per month.

## Gaps to be aware of (fresher-scope)

- **Approved leave has no table yet.** It is listed as a hard rule (HC-4)
  but must be supplied as an input (for example, a leave list or an external
  HR source) until a leave table is added. The engine must treat it as
  authoritative when it becomes available.
- **Process eligibility is coarse.** Today it is derived from `role` and
  `current_process`; a dedicated skill/process mapping can replace it later
  without changing this document's rules.
- **No scoring algorithm is specified here.** Implement HC checks as boolean
  filters first, then a simple additive score or ordered tie-breakers for SC
  rows; keep weights in one place so they can be tuned.
