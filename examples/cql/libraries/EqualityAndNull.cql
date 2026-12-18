library EqualityAndNull version '1.0.0'
codesystem "LOINC": 'http://loinc.org'
define "QSum": (1.5 'kg' + 500 'g') = 2 'kg'
define "Prec Equiv": @2026-06 ~ @2026-06-15
define "Code Eq Display": Code '4548-4' from "LOINC" display 'A' = Code '4548-4' from "LOINC" display 'B'
define "Code Equiv Display": Code '4548-4' from "LOINC" display 'A' ~ Code '4548-4' from "LOINC" display 'B'
define "If Null": if (null as Boolean) then 'A' else 'B'
define "Div Zero": 1 / 0
define "Int Overflow": 2147483647 + 1
define "Where Not": ({ 5, null, 12 }) X where not (X > 9)
