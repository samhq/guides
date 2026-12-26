library Dates version '1.0.0'

define "Add Months": @2026-01-31 + 1 month
define "Add Days DT": @2026-11-03T09:30:00.0+06:00 + 90 days
define "Years Between": years between @1988-04-12 and @2026-04-11
define "Difference In Years": difference in years between @1988-04-12 and @2026-04-11
define "Months Between": months between @2026-01-31 and @2026-02-28
define "Days Between": days between @2026-01-01 and @2026-03-01
define "Date From DT": date from @2026-11-03T09:30:00.0+06:00
define "Year From": year from @2026-11-03
define "Uncertain Compare": @2026 < @2026-06-15
define "Uncertain Equal": @2026-06 = @2026-06-15
define "Same Month": @2026-06-01 same month as @2026-06-30
define "Same Or Before Day": @2026-06-01T10:00:00.0 same day or before @2026-06-01T23:00:00.0
define "Before": @2026-01-01 before @2026-02-01
define "Days Before": @2026-01-01 3 days or less before @2026-01-03
define "Within": @2026-01-10 within 7 days of @2026-01-14
define "Today": Today()
define "Now Is DateTime": Now() is DateTime
define "Duration Weeks": weeks between @2026-01-01 and @2026-01-20
define "Year Interval": Interval[@2026-01-01T00:00:00.0, @2027-01-01T00:00:00.0)

// Intervals
define "Contains Point": Interval[1, 10] contains 5
define "Open Contains": Interval[1, 10) contains 10
define "In Interval": @2026-03-15T00:00:00.0 in "Year Interval"
define "During": Interval[@2026-03-01, @2026-03-10] during Interval[@2026-01-01, @2026-12-31]
define "Overlaps": Interval[1, 5] overlaps Interval[4, 8]
define "Overlaps Before": Interval[1, 5] overlaps before Interval[4, 8]
define "Meets": Interval[1, 5] meets Interval[6, 8]
define "Starts": Interval[1, 3] starts Interval[1, 8]
define "Ends During": Interval[@2026-03-01, @2026-03-10] ends during Interval[@2026-03-05, @2026-03-31]
define "Start Of": start of Interval[@2026-01-01, @2026-12-31]
define "End Of Open": end of Interval[1, 10)
define "Width": width of Interval[3, 10]
define "Includes": Interval[1, 10] includes Interval[2, 5]
define "Union": Interval[1, 5] union Interval[4, 8]
define "Intersect": Interval[1, 5] intersect Interval[4, 8]
define "Except": Interval[1, 10] except Interval[6, 10]
define "Collapse": collapse { Interval[1, 3], Interval[2, 5], Interval[8, 9] }
define "Expand": expand { Interval[1, 3] }
define "Point From": point from Interval[4, 4]
define "Null High": Interval[1, null] contains 1000
define "Starts Within": Interval[@2026-01-05, @2026-02-01] starts 7 days or less after day of start of Interval[@2026-01-01, @2026-12-31]
define "Duration In Days": duration in days of Interval[@2026-01-01, @2026-01-31]

// Part 8, "More operators"
define "Collapse Without Per": collapse { Interval[@2026-01-01T00:00:00.0, @2026-01-03T00:00:00.0], Interval[@2026-01-04T00:00:00.0, @2026-01-06T00:00:00.0] }
define "Collapse Per Day": collapse { Interval[@2026-01-01T00:00:00.0, @2026-01-03T00:00:00.0], Interval[@2026-01-04T00:00:00.0, @2026-01-06T00:00:00.0] } per day
define "Expand Per Day": expand { Interval[@2026-01-01, @2026-01-03] } per day
define "Properly Includes": Interval[1, 10] properly includes Interval[1, 10]
define "Successor Of Date": successor of @2026-12-31
define "Predecessor Of Integer": predecessor of 10
define "Uncertain Months": months between @2026-01 and @2026-03-15
define "Occurs During": Interval[@2026-03-01, @2026-03-10] occurs during Interval[@2026-01-01, @2026-12-31]
