import os
import re
import json
from datetime import date, datetime, timedelta
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from platform.ai import store_queries
from platform.api.schemas import AskStoresResponse


AVAILABLE_TOOLS_SPECS = [
    {
        "name": "sales_by_department",
        "description": "Get sales revenue, units sold, and department share percentage for a store and date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date in YYYY-MM-DD format (default: 2026-10-01)"},
                "end_date": {"type": "string", "description": "End date in YYYY-MM-DD format (default: 2026-10-14)"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"}
            },
            "required": ["start_date", "end_date"]
        }
    },
    {
        "name": "sales_comparison",
        "description": "Compare sales revenue, transaction counts, and basket size between two periods (e.g., week 1 vs week 2).",
        "input_schema": {
            "type": "object",
            "properties": {
                "period_a_start": {"type": "string", "description": "Period A start date YYYY-MM-DD"},
                "period_a_end": {"type": "string", "description": "Period A end date YYYY-MM-DD"},
                "period_b_start": {"type": "string", "description": "Period B start date YYYY-MM-DD"},
                "period_b_end": {"type": "string", "description": "Period B end date YYYY-MM-DD"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"}
            },
            "required": ["period_a_start", "period_a_end", "period_b_start", "period_b_end"]
        }
    },
    {
        "name": "top_items_by_sales",
        "description": "Rank top-selling items by revenue or unit volume sold during a date range.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"},
                "limit": {"type": "integer", "description": "Number of items to return (default: 10)"},
                "order_by": {"type": "string", "enum": ["revenue", "quantity"], "description": "Sort by 'revenue' or 'quantity'"}
            },
            "required": ["start_date", "end_date"]
        }
    },
    {
        "name": "tender_breakdown",
        "description": "Get payment method breakdown (CASH, CARD, MOBILE, CHECK, ACCOUNT) with totals and percentages.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"}
            },
            "required": ["start_date", "end_date"]
        }
    },
    {
        "name": "void_counts_by_staff",
        "description": "Analyze transaction voids, voided line items, total void dollar value, and void rate per staff member.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"}
            },
            "required": ["start_date", "end_date"]
        }
    },
    {
        "name": "hourly_sales_pattern",
        "description": "Analyze customer traffic and sales revenue per hour of the day (busiest hours and peak times).",
        "input_schema": {
            "type": "object",
            "properties": {
                "date_val": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"}
            },
            "required": ["date_val"]
        }
    },
    {
        "name": "reconciliation_status_summary",
        "description": "Summarize End-of-Day cash/EOD reconciliations, discrepancies, and audit flags across stores.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
                "store_id": {"type": "string", "description": "Store ID: 'BL01', 'BL02', or null for all stores"}
            },
            "required": ["start_date", "end_date"]
        }
    },
    {
        "name": "business_account_usage",
        "description": "Review house accounts and corporate customer credit balances, limits, and charge transaction volume.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
                "account_id": {"type": "string", "description": "Specific business account ID (e.g. ACCT-001) or null for all"}
            },
            "required": ["start_date", "end_date"]
        }
    }
]


class AskStoresAgent:
    def __init__(self, db: Session):
        self.db = db

    def answer_question(self, question: str, default_store_id: Optional[str] = None) -> AskStoresResponse:
        """
        Processes a natural language query over store operations data.
        The model ONLY selects tools and formats responses from the tabular output.
        Raw SQL is strictly prohibited.
        """
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if api_key and api_key.startswith("sk-") and len(api_key) > 20:
            try:
                return self._process_with_claude(question, default_store_id, api_key)
            except Exception as e:
                print(f"[5B Ask Stores] Claude API call failed: {e}. Falling back to deterministic tool selector.")

        # Deterministic / offline tool selector
        return self._process_offline(question, default_store_id)

    def _process_with_claude(self, question: str, default_store_id: Optional[str], api_key: str) -> AskStoresResponse:
        from anthropic import Anthropic
        client = Anthropic(api_key=api_key)

        system_prompt = f"""You are 'Ask Your Stores', an operations intelligence assistant for Brightleaf Market.
Today's simulated date range is October 1, 2026 to October 14, 2026.
Available stores: BL01 (Downtown / Old Town), BL02 (Riverside). Default store context: {default_store_id or 'All Stores'}.

RULES:
1. You may ONLY call one of the provided tools to retrieve data.
2. If the user question cannot be answered by any available tool (e.g., weather forecasts, personal advice, supplier details not in POS), DO NOT call a tool. Instead, state plainly:
   "I cannot answer that with the available store operations data. I can only report on sales, departments, items, payment tenders, cashier voids, hourly patterns, reconciliations, and house accounts."
3. When answering from a tool result, you must NEVER invent or recalculate numbers. Quote the exact numbers from the tool table.
4. Keep answers concise, factual, and actionable."""

        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system_prompt,
            tools=AVAILABLE_TOOLS_SPECS,
            messages=[{"role": "user", "content": question}]
        )

        tool_call = next((b for b in response.content if b.type == "tool_use"), None)
        if not tool_call:
            # Model decided the question cannot be answered or responded directly
            direct_text = next((b.text for b in response.content if hasattr(b, "text")), "")
            return AskStoresResponse(
                question=question,
                answer=direct_text or "I cannot answer that with the available store operations data.",
                is_unanswerable=True
            )

        tool_name = tool_call.name
        params = tool_call.input

        # Execute chosen tool
        table_result = self._execute_tool(tool_name, params, default_store_id)

        # Send tool result back to model for final phrasing
        followup = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system_prompt,
            tools=AVAILABLE_TOOLS_SPECS,
            messages=[
                {"role": "user", "content": question},
                {"role": "assistant", "content": response.content},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_call.id,
                            "content": json.dumps(table_result)
                        }
                    ]
                }
            ]
        )

        final_answer = next((b.text for b in followup.content if hasattr(b, "text")), "")

        return AskStoresResponse(
            question=question,
            answer=final_answer,
            tool_called=tool_name,
            parameters=params,
            result_table=table_result.get("rows", []),
            columns=table_result.get("columns", []),
            is_unanswerable=False
        )

    def _process_offline(self, question: str, default_store_id: Optional[str]) -> AskStoresResponse:
        """Deterministic intent and parameter extractor for offline and test runs."""
        q_lower = question.lower()

        # Check for unanswerable questions
        unanswerable_patterns = [
            "weather", "forecast", "who made", "who is the owner", "write a poem", "capital of",
            "stock price", "recipe", "password", "employee address", "salary"
        ]
        if any(p in q_lower for p in unanswerable_patterns):
            return AskStoresResponse(
                question=question,
                answer="I cannot answer that with the available store operations data. I can only report on sales, departments, items, payment tenders, cashier voids, hourly patterns, reconciliations, and house accounts.",
                is_unanswerable=True
            )

        # Store extraction
        store_id = default_store_id
        if "bl01" in q_lower or "old town" in q_lower:
            store_id = "BL01"
        elif "bl02" in q_lower or "riverside" in q_lower:
            store_id = "BL02"

        # Date defaults (full dataset is 2026-10-01 to 2026-10-14)
        start_date = date(2026, 10, 1)
        end_date = date(2026, 10, 14)

        if "week 1" in q_lower or "first week" in q_lower:
            start_date = date(2026, 10, 1)
            end_date = date(2026, 10, 7)
        elif "week 2" in q_lower or "second week" in q_lower:
            start_date = date(2026, 10, 8)
            end_date = date(2026, 10, 14)

        # Tool 1: Sales Comparison
        if "compare" in q_lower or "vs" in q_lower or "growth" in q_lower:
            params = {
                "period_a_start": "2026-10-01",
                "period_a_end": "2026-10-07",
                "period_b_start": "2026-10-08",
                "period_b_end": "2026-10-14",
                "store_id": store_id
            }
            res = self._execute_tool("sales_comparison", params, store_id)
            sales_delta = res["rows"][0]["delta_pct"]
            sales_b = res["rows"][0]["period_b"]
            answer = (
                f"Comparing Week 1 (Oct 1–7) vs Week 2 (Oct 8–14)"
                f"{f' for store {store_id}' if store_id else ' across all stores'}: "
                f"Net sales were ${sales_b} in Week 2, representing a change of {sales_delta}. "
                f"Transaction volume shifted by {res['rows'][1]['delta_pct']}."
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="sales_comparison",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Tool 2: Void counts by staff
        if "void" in q_lower or "cashier" in q_lower or "staff" in q_lower:
            params = {"start_date": str(start_date), "end_date": str(end_date), "store_id": store_id}
            res = self._execute_tool("void_counts_by_staff", params, store_id)
            top_void = res["rows"][0] if res["rows"] else None
            answer = (
                f"Across {res['date_range']}, staff member '{top_void['staff_id']}' logged the highest void volume "
                f"with {top_void['cancelled_transactions']} cancelled transactions and {top_void['voided_lines']} voided lines "
                f"({top_void['total_void_value']} total void value, {top_void['void_rate']} cancellation rate)."
                if top_void else "No void activity found for the specified period."
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="void_counts_by_staff",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Tool 3: Tender breakdown
        if "tender" in q_lower or "payment" in q_lower or "cash" in q_lower or "card" in q_lower:
            params = {"start_date": str(start_date), "end_date": str(end_date), "store_id": store_id}
            res = self._execute_tool("tender_breakdown", params, store_id)
            card = next((r for r in res["rows"] if r["tender_type"] == "CARD"), None)
            cash = next((r for r in res["rows"] if r["tender_type"] == "CASH"), None)
            answer = (
                f"Between {res['date_range']}, total tender collected was ${res['total_collected']}. "
                f"Cards accounted for ${card['total_amount'] if card else 0} ({card['share_pct'] if card else '0%'}), "
                f"while cash accounted for ${cash['total_amount'] if cash else 0} ({cash['share_pct'] if cash else '0%'})."
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="tender_breakdown",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Tool 4: Hourly sales pattern
        if "hour" in q_lower or "busiest" in q_lower or "traffic" in q_lower or "peak" in q_lower:
            target_date = date(2026, 10, 10)  # default sample day
            params = {"date_val": str(target_date), "store_id": store_id}
            res = self._execute_tool("hourly_sales_pattern", params, store_id)
            peak_hour = next((r for r in res["rows"] if r["status"] == "PEAK HOUR"), res["rows"][0] if res["rows"] else None)
            answer = (
                f"On {res['date']}{f' for {store_id}' if store_id else ''}, peak customer activity was observed during "
                f"{peak_hour['hour']} with ${peak_hour['net_revenue']} in revenue across {peak_hour['transactions']} transactions."
                if peak_hour else "No hourly traffic recorded."
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="hourly_sales_pattern",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Tool 5: Reconciliation status
        if "reconcil" in q_lower or "discrepanc" in q_lower or "eod" in q_lower or "anomaly" in q_lower:
            params = {"start_date": str(start_date), "end_date": str(end_date), "store_id": store_id}
            res = self._execute_tool("reconciliation_status_summary", params, store_id)
            anomalies = [r for r in res["rows"] if r["status"] == "DISCREPANCY"]
            answer = (
                f"Found {len(anomalies)} reconciliation discrepancy records across {res['date_range']}. "
                + (f"Notable variance on {anomalies[0]['date']} ({anomalies[0]['store_id']}): ${anomalies[0]['discrepancy']} discrepancy ({anomalies[0]['notes']})." if anomalies else "All days reconciled within tolerance.")
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="reconciliation_status_summary",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Tool 6: Business Accounts
        if "business account" in q_lower or "house account" in q_lower or "credit" in q_lower:
            params = {"start_date": str(start_date), "end_date": str(end_date), "account_id": None}
            res = self._execute_tool("business_account_usage", params, store_id)
            top_acc = res["rows"][0] if res["rows"] else None
            answer = (
                f"There are {len(res['rows'])} active business accounts. "
                + (f"Top spender was '{top_acc['business_name']}' with ${top_acc['period_charges_total']} charged across {top_acc['period_charges_count']} purchases (current balance: ${top_acc['current_balance']})." if top_acc else "")
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="business_account_usage",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Tool 7: Top items
        if "item" in q_lower or "product" in q_lower or "best" in q_lower or "seller" in q_lower:
            params = {"start_date": str(start_date), "end_date": str(end_date), "store_id": store_id, "limit": 5, "order_by": "revenue"}
            res = self._execute_tool("top_items_by_sales", params, store_id)
            top_it = res["rows"][0] if res["rows"] else None
            answer = (
                f"The #1 best-selling item for {res['date_range']} was '{top_it['description']}' "
                f"with ${top_it['total_revenue']} in revenue ({top_it['units_sold']} units sold)."
                if top_it else "No item sales data found."
            )
            return AskStoresResponse(
                question=question,
                answer=answer,
                tool_called="top_items_by_sales",
                parameters=params,
                result_table=res.get("rows", []),
                columns=res.get("columns", []),
                is_unanswerable=False
            )

        # Default fallback tool: Sales by Department
        params = {"start_date": str(start_date), "end_date": str(end_date), "store_id": store_id}
        res = self._execute_tool("sales_by_department", params, store_id)
        top_dept = res["rows"][0] if res["rows"] else None
        answer = (
            f"Total store sales between {res['date_range']} were ${res['total_store_sales']}. "
            f"The leading department was '{top_dept['department_name']}' with ${top_dept['net_sales']} ({top_dept['share_pct']} share)."
            if top_dept else "No sales data found."
        )
        return AskStoresResponse(
            question=question,
            answer=answer,
            tool_called="sales_by_department",
            parameters=params,
            result_table=res.get("rows", []),
            columns=res.get("columns", []),
            is_unanswerable=False
        )

    def _execute_tool(self, name: str, params: dict, default_store_id: Optional[str]) -> Dict[str, Any]:
        """Calls the Python function in store_queries with Decimal validation."""
        def parse_d(val: Any) -> date:
            if isinstance(val, date):
                return val
            if isinstance(val, str):
                return datetime.strptime(val, "%Y-%m-%d").date()
            return date.today()

        store_id = params.get("store_id") or default_store_id

        if name == "sales_by_department":
            s_date = parse_d(params.get("start_date", "2026-10-01"))
            e_date = parse_d(params.get("end_date", "2026-10-14"))
            return store_queries.sales_by_department(self.db, s_date, e_date, store_id)

        elif name == "sales_comparison":
            p_a_s = parse_d(params.get("period_a_start", "2026-10-01"))
            p_a_e = parse_d(params.get("period_a_end", "2026-10-07"))
            p_b_s = parse_d(params.get("period_b_start", "2026-10-08"))
            p_b_e = parse_d(params.get("period_b_end", "2026-10-14"))
            return store_queries.sales_comparison(self.db, p_a_s, p_a_e, p_b_s, p_b_e, store_id)

        elif name == "top_items_by_sales":
            s_date = parse_d(params.get("start_date", "2026-10-01"))
            e_date = parse_d(params.get("end_date", "2026-10-14"))
            limit = int(params.get("limit", 10))
            order_by = params.get("order_by", "revenue")
            return store_queries.top_items_by_sales(self.db, s_date, e_date, store_id, limit, order_by)

        elif name == "tender_breakdown":
            s_date = parse_d(params.get("start_date", "2026-10-01"))
            e_date = parse_d(params.get("end_date", "2026-10-14"))
            return store_queries.tender_breakdown(self.db, s_date, e_date, store_id)

        elif name == "void_counts_by_staff":
            s_date = parse_d(params.get("start_date", "2026-10-01"))
            e_date = parse_d(params.get("end_date", "2026-10-14"))
            return store_queries.void_counts_by_staff(self.db, s_date, e_date, store_id)

        elif name == "hourly_sales_pattern":
            d_val = parse_d(params.get("date_val", "2026-10-10"))
            return store_queries.hourly_sales_pattern(self.db, d_val, store_id)

        elif name == "reconciliation_status_summary":
            s_date = parse_d(params.get("start_date", "2026-10-01"))
            e_date = parse_d(params.get("end_date", "2026-10-14"))
            return store_queries.reconciliation_status_summary(self.db, s_date, e_date, store_id)

        elif name == "business_account_usage":
            s_date = parse_d(params.get("start_date", "2026-10-01"))
            e_date = parse_d(params.get("end_date", "2026-10-14"))
            acc_id = params.get("account_id")
            return store_queries.business_account_usage(self.db, s_date, e_date, acc_id)

        else:
            raise ValueError(f"Unknown tool name: {name}")
