# MK Wrangler Studio Pro - Frequently Asked Questions (FAQ)

**Q: What is MK Wrangler Studio Pro?**

A: It is a desktop application for Windows, macOS, and Linux that allows you to easily import, clean, query, transform, and visualize data from local files like CSVs and Excel spreadsheets.

---

**Q: What kind of SQL does the editor support?**

A: The application uses DuckDB as its database engine. Therefore, it supports the DuckDB dialect of SQL, which is highly compatible with PostgreSQL and standard SQL, with many added features for fast analytical queries.

---

**Q: Does transforming a table modify my original data?**

A: No. All transformation and cleaning operations are non-destructive. When you remove duplicates, drop nulls, or apply changes in the Transform Studio, the application creates a *new* table with the modifications. Your original table is never touched. New tables are versioned (e.g., `my_data_v2`, `my_data_v3`) to keep your workflow clear.

---

**Q: What is the `system_logs` table?**

A: The `system_logs` table is an internal audit log. The application records all major actions (e.g., "Application Initialized", "Query Executed", "Data Imported") into this table so you have a complete history of what has happened during your session. You can query it like any other table.

---

**Q: Can I connect to a remote database like PostgreSQL or a cloud data warehouse?**

A: Not in the current version (v1.0.0). The application is designed for working with local files. Support for external database connections is planned for a future release.

---

**Q: How large of a file can I import?**

A: This depends on your computer's available RAM. Since the data is processed in-memory by DuckDB, you can typically handle datasets that are significantly larger than your available RAM, but performance will be best if the data fits comfortably in memory.

---

**Q: Where is my data stored?**

A: The data is stored in a file-based DuckDB database named `analysis_data.db` located in the same directory as the application. All the tables you create are persisted in this file between sessions.

---

**Q: Is my query history saved if I close the application?**

A: Yes. Your SQL query history is automatically saved to a file named `.query_history.txt` in the application directory when you close the studio, and it is reloaded the next time you open it.
