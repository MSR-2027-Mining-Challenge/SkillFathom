---
name: csv-summary
description: Summarizes a CSV file the user points to (column names, row count, basic statistics).
---
# CSV summary

When the user asks for a summary of a CSV file:

1. Ask which file to summarize if it is not clear.
2. Read the file and report the column names, the number of rows, and the mean, minimum and maximum
   of each numeric column.
3. Do not modify the file. Show the summary as a Markdown table.
