library Basics version '1.0.0'

// Literals
define "An Integer": 42
define "A Long": 42L
define "A Decimal": 3.14
define "A String": 'Hello'
define "A Boolean": true
define "A Date": @2026-11-03
define "A DateTime": @2026-11-03T09:30:00.0+06:00
define "A Time": @T09:30:00
define "A Quantity": 7.2 '%'
define "A Weight": 70 'kg'
define "A Ratio": 1 'mg' : 2 'mL'
define "A List": { 1, 2, 3 }
define "A Tuple": Tuple { name: 'Amina', age: 38 }
define "An Interval": Interval[1, 10)

// Arithmetic
define "Integer Division": 7 div 2
define "Modulo": 7 mod 2
define "Decimal Division": 7 / 2
define "Power": 2 ^ 10
define "Round": Round(3.14159, 2)
define "Truncate": Truncate(3.9)
define "Abs": Abs(-5)
define "Quantity Sum": 1.5 'kg' + 500 'g'
define "Convert Quantity": convert 5 'mg' to 'g'

// Comparison and equality
define "Equal": 1 = 1
define "Not Equal": 1 != 2
define "String Equal Case": 'abc' = 'ABC'
define "String Equivalent Case": 'abc' ~ 'ABC'
define "Null Equal": (null as Integer) = (null as Integer)
define "Null Equivalent": (null as Integer) ~ (null as Integer)
define "Decimal Equal": 1.0 = 1.00
define "Compare Quantities": 1 'kg' > 900 'g'

// Three-valued logic
define "True And Null": true and null
define "False And Null": false and null
define "True Or Null": true or null
define "Not Null": not (null as Boolean)
define "Null Is Null": null is null
define "Coalesce": Coalesce(null, null, 'fallback')
define "Is True of Null": (null as Boolean) is true
define "Implies": false implies null

// Strings
define "Concat": 'Amina' + ' ' + 'Rahman'
define "Concat Null": 'Amina' + null
define "Concat Amp": 'Amina' & null
define "Length": Length('Amina')
define "Upper": Upper('amina')
define "Substring": Substring('Hemoglobin', 0, 4)
define "StartsWith": StartsWith('Hemoglobin A1c', 'Hemo')
define "Matches": Matches('A1c-123', 'A1c-[0-9]+')
define "Split": Split('a,b,c', ',')
define "Combine": Combine({ 'a', 'b', 'c' }, '-')
define "PositionOf": PositionOf('A1c', 'Hemoglobin A1c')
define "ToString": ToString(42)
define "ToInteger": ToInteger('42')
define "ToDecimal Bad": ToDecimal('abc')

// Conditionals
define "If Else": if 5 > 3 then 'big' else 'small'
define "Case":
  case
    when 7.2 < 5.7 then 'normal'
    when 7.2 < 6.5 then 'prediabetes range'
    else 'diabetes range'
  end
define "Case Selector":
  case 'female'
    when 'male' then 'M'
    when 'female' then 'F'
    else 'U'
  end

// Lists
define "Exists": exists { 1, 2 }
define "Exists Empty": exists { }
define "Exists Null List": exists ({ null } as List<Integer>)
define "Count": Count({ 1, 2, null, 4 })
define "Sum": Sum({ 1, 2, 3 })
define "Avg": Avg({ 1.0, 2.0, 6.0 })
define "Min": Min({ 5, 3, 9 })
define "Max": Max({ @2026-01-01, @2026-06-01 })
define "First": First({ 'a', 'b', 'c' })
define "Last": Last({ 'a', 'b', 'c' })
define "Indexer": { 'a', 'b', 'c' }[1]
define "In": 2 in { 1, 2, 3 }
define "Contains": { 1, 2, 3 } contains 2
define "Union": { 1, 2 } union { 2, 3 }
define "Intersect": { 1, 2, 3 } intersect { 2, 3, 4 }
define "Except": { 1, 2, 3 } except { 2 }
define "Distinct": distinct { 1, 1, 2 }
define "Flatten": flatten { { 1, 2 }, { 3 } }
define "Singleton": singleton from { 'only' }
define "Includes": { 1, 2, 3 } includes { 1, 3 }
define "Empty Sum": Sum(List<Integer>{})
define "Median": Median({ 1, 3, 5, 100 })
define "AllTrue": AllTrue({ true, true })
define "AnyTrue": AnyTrue({ false, true })
define "Skip": Skip({ 1, 2, 3, 4 }, 2)
define "Take": Take({ 1, 2, 3, 4 }, 2)
define "Tail": Tail({ 1, 2, 3 })
define "Index Of": IndexOf({ 'a', 'b' }, 'b')

// Part 5, "Conditionals" and "Tuples"
define "Size": if 5 > 3 then 'big' else 'small'

define "HbA1c Band":
  case
    when 7.2 < 5.7 then 'normal'
    when 7.2 < 6.5 then 'prediabetes range'
    else 'diabetes range'
  end

define "Gender Letter":
  case 'female'
    when 'male' then 'M'
    when 'female' then 'F'
    else 'U'
  end

define "Summary": Tuple { name: 'Amina', age: 38 }
define "Summary Age": "Summary".age

// Part 13, "Raising an error or a warning": Message returns its first argument, and reports when the condition is true
define "Checked Number": Message(5, true, 'NUMBER-1', 'Warning', 'checked the number')
