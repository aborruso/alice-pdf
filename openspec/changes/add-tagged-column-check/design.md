## Decisions

- **Row by row**, not page by page: a page can hold two tables with different columns. For each row, the borders are the vertical lines that cross it.
- **Merged cells**: the row is a sequence of cells, those covered by a `RowSpan` of a previous row included. The check needs one border more than the cells, otherwise the row is not checked.
- **Prudent**: a cell is reported only if both the start and the centre of its text are outside the declared column. Text that overflows a border is not reported.
- **Lines of charts and maps** are not borders: curves are ignored, and a row is not checked when two of its cells fall between the same borders or when all of it is moved by the same step.
- **Never guess**: without borders the page is reported as not checked.

## Risks

- Tables without vertical lines cannot be checked → stated in the output and in the help
