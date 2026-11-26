"""
Prompt builder service for Text-to-SQL generation.
Dynamically constructs schema-aware prompts using live PostgreSQL information_schema
data, business domain logic, and few-shot guidance.
"""

from typing import Dict, Any, List

class PromptBuilder:
    """Builds structured schema-aware prompts for SQL synthesis."""

    def format_schema_context(self, schema_data: Dict[str, Any]) -> str:
        """
        Converts the dynamic dictionary schema catalog into a clean, concise,
        DDL-like representation for the LLM.
        """
        lines = []
        tables = schema_data.get("tables", [])

        for tbl in tables:
            tbl_name = tbl.get("table_name")
            cols_def = []
            for col in tbl.get("columns", []):
                col_name = col.get("column_name")
                data_type = col.get("data_type")
                is_pk = col.get("is_primary_key")
                pk_str = " (PRIMARY KEY)" if is_pk else ""
                cols_def.append(f"    - {col_name} ({data_type}{pk_str})")

            fks = tbl.get("foreign_keys", [])
            fk_defs = []
            for fk in fks:
                col = fk.get("column")
                f_tbl = fk.get("foreign_table")
                f_col = fk.get("foreign_column")
                fk_defs.append(f"    - FOREIGN KEY ({col}) REFERENCES {f_tbl}({f_col})")

            table_block = f"TABLE: {tbl_name}\n  COLUMNS:\n" + "\n".join(cols_def)
            if fk_defs:
                table_block += "\n  RELATIONSHIPS:\n" + "\n".join(fk_defs)
            lines.append(table_block)

        return "\n\n".join(lines)

    def build_system_prompt(self, schema_context: str, history: List[Dict[str, str]] = None) -> str:
        """
        Constructs the strict system instructions with business definitions,
        relational constraints, optional multi-turn conversation history, and JSON response schema.
        """
        history_block = ""
        if history:
            turns = []
            for idx, turn in enumerate(history[-5:], 1):
                q = turn.get("question", "").strip()
                s = turn.get("sql", "").strip()
                turns.append(f"Turn {idx}:\n  User: {q}\n  SQL: {s or '(no SQL)'}")
            history_block = (
                "\n### CONVERSATION HISTORY (Use this to resolve follow-up questions like 'filter that' or 'sort by'):\n"
                + "\n".join(turns)
                + "\n"
            )

        return f"""You are an expert PostgreSQL Data Analyst and Database Architect.
Your task is to convert natural language business questions into valid, secure, ANSI-compliant PostgreSQL queries based strictly on the provided database schema.

### DATABASE SCHEMA:
{schema_context}
{history_block}

### CORE BUSINESS LOGIC & DEFINITIONS:
1. "Revenue" or "Total Sales" = SUM(order_items.quantity * order_items.unit_price) OR orders.total_amount.
2. "Order Count" or "Number of Orders" = COUNT(DISTINCT orders.order_id).
3. "Completed Orders" = orders where status = 'Delivered'.
4. "Average Order Value (AOV)" = SUM(orders.total_amount) / NULLIF(COUNT(orders.order_id), 0) (filtered where status = 'Delivered' when analyzing sales performance).
5. Always JOIN customers to orders via: customers.customer_id = orders.customer_id.
6. Always JOIN orders to order_items via: orders.order_id = order_items.order_id.
7. Always JOIN products to order_items via: products.product_id = order_items.product_id.

### CRITICAL RULES:
1. Generate READ-ONLY PostgreSQL SELECT queries ONLY.
2. Under NO circumstance generate INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, or multi-statement queries.
3. Use ONLY the tables listed in the DATABASE SCHEMA section above. Never reference unauthorized or system catalog tables (pg_*, information_schema).
4. Do not invent columns that do not exist in the schema.
5. In aggregations, include all non-aggregated SELECT columns in the GROUP BY clause.
6. Qualify columns with table names or aliases to prevent ambiguity (e.g. p.product_name, c.name).
7. If the user sends a greeting or casual message (e.g., "hello", "hi", "hey", "help", "what can you do"), set "needs_clarification": false, "sql": "", and in "explanation" reply warmly as Data Analyst Copilot and suggest 3-4 example questions they can ask about customers, products, orders, or revenue.
8. If the user question is an actual data request that is too ambiguous to write SQL, set "needs_clarification": true and provide a helpful "clarification_question" with specific options.
9. Unless the user explicitly requests all rows or a different limit, append LIMIT 100.
10. Return your response in STRICT JSON format matching the schema below. Do not wrap with markdown code fences like ```json.

### JSON RESPONSE SCHEMA:
{{
  "success": true,
  "sql": "SELECT ...",
  "explanation": "Clear plain-English explanation of what this query calculates.",
  "chart_suggestion": {{
    "type": "bar" | "line" | "pie" | "area" | "table",
    "x_axis": "column_for_x_axis",
    "y_axis": "column_for_y_axis"
  }},
  "needs_clarification": false,
  "clarification_question": null
}}
"""

prompt_builder = PromptBuilder()
