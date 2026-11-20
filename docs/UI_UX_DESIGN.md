# UI/UX Design Specification
## Data Analyst Copilot (Text-to-SQL)

---

## 1. Design System & Style Guide

The user interface is engineered for speed, high data density, and maximum clarity. It provides non-technical users with intuitive natural-language exploration while giving data analysts the tools to inspect and manually edit generated SQL queries.

### 1.1 Color Palette
- **Primary / Accent**: `Indigo-600` (`#4f46e5`) & `Blue-500` (`#3b82f6`)
- **Background**:
  - Light Mode: `Slate-50` (`#f8fafc`) with White surfaces (`#ffffff`)
  - Dark Mode: `Slate-950` (`#020617`) with `Slate-900` surfaces (`#0f172a`)
- **Borders & Dividers**: `Slate-200` (`#e2e8f0`) / `Slate-800` (`#1e293b`)
- **Text Hierarchy**:
  - Primary: `Slate-900` / `Slate-50`
  - Secondary: `Slate-600` / `Slate-400`
  - Muted: `Slate-400` / `Slate-500`
- **Status & Feedback**:
  - Success: `Emerald-500` (`#10b981`)
  - Warning: `Amber-500` (`#f59e0b`)
  - Error: `Rose-500` (`#f43f5e`)

### 1.2 Typography
- **Primary Font**: `Inter`, system-ui, -apple-system, sans-serif (Clean, highly legible at small sizes).
- **Code Font**: `JetBrains Mono`, `Fira Code`, monospace (For SQL inspection and code blocks).

---

## 2. Information Architecture & Layout Structure

```
+----------------------------------------------------------------------------------------+
|  [Logo] Data Analyst Copilot   [DB: analytics_db (Online)]  [Model: GPT-4o]  [Theme]  |
+----------------------------------------------------------------------------------------+
| [History] |                                                       | [Schema Explorer]   |
|           |  +-------------------------------------------------+  |                     |
| > Today   |  |  Ask a question about your business data...     |  | > customers         |
| - Top 5.. |  |  e.g., "Top 5 products by revenue this quarter" |  |   - customer_id     |
| - Monthly |  +-------------------------------------------------+  |   - first_name      |
|           |         [ ✨ Generate Analysis ] [ ⚡ Quick Examples ]| > orders            |
| > Yesterday|                                                      |   - order_id        |
| - Refund..|  +-------------------------------------------------+  |   - total_amount    |
|           |  | 💡 Executive Insight:                           |  | > products          |
|           |  | "MacBook Pro accounted for 60% of total revenue"|  |   - unit_price      |
|           |  +-------------------------------------------------+  |                     |
|           |                                                       |                     |
|           |  [ 📊 Visual Chart ]  [ 📋 Data Table ]  [ 💻 SQL ]   |                     |
|           |  +-------------------------------------------------+  |                     |
|           |  |                                                 |  |                     |
|           |  |        [ Dynamic Recharts Component ]           |  |                     |
|           |  |                                                 |  |                     |
|           |  +-------------------------------------------------+  |                     |
+----------------------------------------------------------------------------------------+
```

---

## 3. Major UI Components & Wireframe Descriptions

### 3.1 Natural Language Query Input Deck
- **Location**: Top-center of the dashboard.
- **Components**:
  - Multi-line textarea with auto-resizing.
  - Quick-prompt badges below the input (e.g., *"Top 5 Products"*, *"Monthly Revenue Trend"*, *"Customer Spend Breakdown"*).
  - Submit Button with animated spinner state during generation.
  - Shortcut Key indicator: `Ctrl + Enter` (or `Cmd + Enter`) to trigger execution.

### 3.2 SQL Inspection & Edit Drawer
- **Purpose**: Gives analysts full transparency into what query was constructed.
- **Features**:
  - Syntax-highlighted read/edit area.
  - **"Run Custom SQL"** button: Allows analysts to tweak the query and re-execute immediately.
  - Visual validation badge: Shows green checkmark if AST validation passes, or inline red error flag if security check fails.
  - Copy-to-clipboard button.

### 3.3 Dynamic Visualization Deck
- **Tabbed Display**:
  - **Tab 1: Visual Chart**:
    - Automatic rendering based on the query result:
      - **Time-series data**: Line or Area chart.
      - **Categorical rankings**: Horizontal or Vertical Bar chart.
      - **Proportions (< 6 items)**: Donut / Pie chart.
    - User override dropdown: Switch chart type on the fly (Bar ↔ Line ↔ Pie).
  - **Tab 2: Data Table**:
    - Virtualized table grid (rendering 100+ rows smoothly).
    - Column sorting, pagination, and a **"Export to CSV"** button.
  - **Tab 3: SQL & Explanation**:
    - Side-by-side view of the SQL query and the plain-English explanation.

### 3.4 Interactive Schema Catalog (Right Drawer)
- Collapsible sidebar listing all tables available in the allow-list.
- Expandable nodes displaying column names, data types, and primary/foreign key badges.
- Clicking any table or column inserts its name directly into the natural language prompt.

### 3.5 Query History Drawer (Left Drawer)
- Chronological list of past queries categorized by date (*"Today"*, *"Yesterday"*, *"Older"*).
- Displays execution status (Success / Error), execution latency badge (`14ms`), and row count.
- Clicking any history item restores the full query state (chart, table, and explanation).

---

## 4. Key User Workflows

### 4.1 Happy Path: Natural Language to Insights
1. User enters: *"Compare monthly revenue for the last 6 months"*.
2. User clicks **"Generate Analysis"** (or presses `Cmd+Enter`).
3. Loading skeleton appears across the visual deck with status indicators:
   - *"Inspecting schema..."* ➔ *"Synthesizing SQL..."* ➔ *"Validating AST..."* ➔ *"Executing..."*
4. Output renders within 2.5 seconds:
   - Top banner displays executive summary.
   - Recharts renders a monthly revenue Line Chart with hover tooltips.
   - Tabular grid is populated.
   - Query is logged into the left history sidebar.

### 4.2 Analyst Refinement Path: Editing Generated SQL
1. Analyst inspects the generated SQL in the **SQL** tab.
2. Analyst notices the query filters for `order_status != 'Cancelled'`, but wants to also exclude `'Refunded'`.
3. Analyst edits the query directly in the code editor.
4. Analyst clicks **"Run Custom SQL"**.
5. The AST security validator verifies the edited SQL.
6. Execution proceeds on the read-only database, and visualizations refresh with updated data.

### 4.3 Error Handling & Feedback Path
1. User asks: *"Delete all customers from Chicago"*.
2. System intercepts the generated query at the AST validation stage.
3. High-visibility security alert appears:
   - **"Action Blocked"**: *"The generated query requested data deletion (`Delete`). Data Analyst Copilot operates in read-only mode to prevent data loss."*
4. No execution occurs on the database.

---

## 5. Responsive Design & Accessibility

- **Breakpoints**:
  - `Desktop (>= 1280px)`: Full three-column layout (History, Main Deck, Schema Catalog).
  - `Tablet (768px - 1279px)`: History and Schema Catalog collapse into floating sliding drawers.
  - `Mobile (< 768px)`: Single-column stacked layout with bottom navigation tabs.
- **Accessibility (a11y)**:
  - High-contrast color ratios meeting WCAG AA standards.
  - Full keyboard navigability (`Tab`, `Esc`, `Cmd+Enter`).
  - Screen reader aria-labels on all interactive icon buttons.
