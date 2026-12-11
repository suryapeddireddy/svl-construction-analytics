# SVL Constructions — Project Context

- **Project**: SVL Constructions — Project Cost, Material Variance & Vendor Analytics (medium-complexity Python + SQL data analytics portfolio project).
- **Stack**: Python (`pandas`, `sqlite3`, `matplotlib`/`seaborn` or `streamlit`) and SQL (SQLite).
- **Schema Plan (4 relational tables)**:
  1. `projects` (Master site & budget list)
  2. `vendors` (Material & subcontractor suppliers)
  3. `material_purchases` (Procurement logs with BOQ vs. actual rates & delivery delays)
  4. `site_progress_logs` (Weekly schedule completion & labor burn)
- **Workflow Rule**: Work strictly one small modular step at a time. Never generate multiple tables, scripts, or phases unless explicitly asked.
