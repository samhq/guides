library QueryBasics version '1.0.0'
define "Return Distinct": ({ 1, 1, 2 }) X return X
define "Return All": ({ 1, 1, 2 }) X return all X
define "Sort Desc": ({ 3, 1, 2 }) X sort desc
define "Where Simple": ({ 3, 1, 2 }) X where X > 1
define "Tuple Sort": ({ Tuple { n: 'b', v: 2 }, Tuple { n: 'a', v: 1 } }) T sort by v
define "Single Source": (4) X return X * 2
define "Aggregate Product": ({ 1, 2, 3, 4 }) X aggregate result starting 1: result * X

// Part 7, "Aggregate clauses"
define "Product":
  ({ 1, 2, 3, 4 }) X
    aggregate result starting 1: result * X
