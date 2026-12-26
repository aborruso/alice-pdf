#set document(title: "Table across pages")
#set page(width: 9cm, height: 6cm, margin: 1cm)
#table(
  columns: 3,
  table.header([Nome], table.cell(colspan: 2)[Valori doppi]),
  table.cell(rowspan: 2)[Alfa beta], [1], [],
  [3], [4],
  ..range(12).map(i => ([riga #i], [], [v#i])).flatten(),
)
