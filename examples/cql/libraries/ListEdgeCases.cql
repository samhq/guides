library ListEdgeCases version '1.0.0'
define "AllTrue Empty": AllTrue(List<Boolean>{})
define "AnyTrue Empty": AnyTrue(List<Boolean>{})
define "List Eq": { 1, 2 } = { 1, 2 }
define "List Eq Order": { 1, 2 } = { 2, 1 }
define "IndexOf Missing": IndexOf({ 'a' }, 'z')
define "First Empty": First(List<Integer>{})
define "List Eq Null": { 1, null } = { 1, null }
define "List Equiv Null": { 1, null } ~ { 1, null }
