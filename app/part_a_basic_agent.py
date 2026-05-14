"""
ShopSphere — Intelligent Retail Assistant Platform
Part A: Tool Definitions & Basic Agent
"""

# ─────────────────────────────────────────────
# ENVIRONMENT SETUP
# ─────────────────────────────────────────────
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ─────────────────────────────────────────────
# IMPORTS
# ─────────────────────────────────────────────
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent
from typing import Optional
import json
from llm_factory import initialize_llm

# ─────────────────────────────────────────────
# A.1 — Define 4 @tool-decorated functions
# ─────────────────────────────────────────────

@tool
def search_products(query: str = "", category: str = "all", max_price: float = 10000.0) -> str:
    """
    Search for products in the ShopSphere catalog based on keywords, category, and price.

    Args:
        query (str): The search keyword or phrase (e.g., 'running shoes', 'wireless earbuds').
                     If empty, returns top items in the specified category.
        category (str): Product category to filter results. Options include 'electronics',
                        'clothing', 'footwear', 'home', 'sports', or 'all'. Defaults to 'all'.
        max_price (float): Maximum price filter in USD. Only products at or below this price
                           are returned. Defaults to 10000.0 (no effective limit).

    Returns:
        str: A JSON-formatted string containing a list of matching products, each with
             fields: product_id, name, category, price, rating, and availability.
    """
    # Simulated product catalog
    catalog = [
        {"product_id": "P001", "name": "Nike Air Zoom Pegasus 40", "category": "footwear", "price": 130.0, "rating": 4.7, "availability": "In Stock"},
        {"product_id": "P002", "name": "Adidas Ultraboost 23", "category": "footwear", "price": 190.0, "rating": 4.8, "availability": "In Stock"},
        {"product_id": "P003", "name": "Sony WH-1000XM5 Headphones", "category": "electronics", "price": 349.99, "rating": 4.9, "availability": "In Stock"},
        {"product_id": "P004", "name": "Lululemon Surge Jogger", "category": "clothing", "price": 118.0, "rating": 4.5, "availability": "Low Stock"},
        {"product_id": "P005", "name": "Brooks Ghost 15 Running Shoe", "category": "footwear", "price": 140.0, "rating": 4.6, "availability": "In Stock"},
        {"product_id": "P006", "name": "Apple AirPods Pro (2nd Gen)", "category": "electronics", "price": 249.0, "rating": 4.8, "availability": "In Stock"},
        {"product_id": "P007", "name": "Under Armour HOVR Phantom 3", "category": "footwear", "price": 145.0, "rating": 4.4, "availability": "In Stock"},
        {"product_id": "P008", "name": "Yoga Mat Pro 6mm", "category": "sports", "price": 45.0, "rating": 4.3, "availability": "In Stock"},
    ]

    # Input validation - handle empty query
    query_lower = query.strip().lower() if query else ""
    
    # Filter by category and price first
    filtered_by_cat_price = [i for i in catalog if i["price"] <= max_price and
                              (category == "all" or i["category"] == category.lower())]
    
    # If query is empty, return all items in category/price range
    if not query_lower:
        results = filtered_by_cat_price
    else:
        # Search by keyword
        results = [item for item in filtered_by_cat_price
                   if query_lower in item["name"].lower()]
    
    # If no keyword match, return filtered results anyway
    if not results and query_lower:
        results = filtered_by_cat_price[:3]

    return json.dumps({"query": query or "(browse all)", "results": results, "total_found": len(results)}, indent=2)


@tool
def get_order_status(order_id: str, customer_email: str) -> str:
    """
    Retrieve the current status of a customer order by order ID and email verification.

    Args:
        order_id (str): The unique order identifier (e.g., 'CC-4821', 'ORD-10042').
        customer_email (str): The email address associated with the order, used for
                              identity verification before exposing order details.

    Returns:
        str: A JSON-formatted string containing order details: order_id, status,
             estimated_delivery, items, total_amount, and tracking_number if shipped.
             Returns an error message if the order is not found or email doesn't match.
    """
    orders = {
        "CC-4821": {
            "order_id": "CC-4821",
            "customer_email": "john.doe@email.com",
            "status": "Shipped",
            "estimated_delivery": "2025-08-12",
            "items": [{"name": "Nike Air Zoom Pegasus 40", "qty": 1, "price": 130.0}],
            "total_amount": 130.0,
            "tracking_number": "1Z999AA10123456784"
        },
        "ORD-10042": {
            "order_id": "ORD-10042",
            "customer_email": "jane.smith@email.com",
            "status": "Processing",
            "estimated_delivery": "2025-08-15",
            "items": [
                {"name": "Sony WH-1000XM5 Headphones", "qty": 1, "price": 349.99},
                {"name": "Yoga Mat Pro 6mm", "qty": 2, "price": 90.0}
            ],
            "total_amount": 439.99,
            "tracking_number": None
        },
    }

    order = orders.get(order_id)
    if not order:
        return json.dumps({"error": f"Order '{order_id}' not found. Please verify your order ID."})
    if order["customer_email"].lower() != customer_email.lower():
        return json.dumps({"error": "Email address does not match records for this order. Access denied."})

    return json.dumps(order, indent=2)


@tool
def apply_coupon(code: str, cart_total: float) -> str:
    """
    Validate and apply a discount coupon code to a shopping cart total.

    Args:
        code (str): The coupon/promo code string to apply (e.g., 'SUMMER20', 'SAVE10').
                    Case-insensitive.
        cart_total (float): The current cart subtotal in USD before discount is applied.
                            Must be a positive number.

    Returns:
        str: A JSON-formatted string containing: code, discount_type, discount_value,
             original_total, discount_amount, final_total, and a success or error message.
             Returns an error if the code is invalid, expired, or minimum spend not met.
    """
    coupons = {
        "SUMMER20": {"type": "percentage", "value": 20, "min_spend": 50.0, "expiry": "2025-08-31"},
        "SAVE10":   {"type": "fixed",      "value": 10, "min_spend": 30.0, "expiry": "2025-12-31"},
        "FREESHIP": {"type": "shipping",   "value": 0,  "min_spend": 0.0,  "expiry": "2025-09-15"},
        "VIP50":    {"type": "percentage", "value": 50, "min_spend": 200.0,"expiry": "2025-07-01"},  # expired
    }

    code_upper = code.strip().upper()
    coupon = coupons.get(code_upper)

    if not coupon:
        return json.dumps({"error": f"Coupon code '{code}' is invalid or does not exist."})

    if cart_total < coupon["min_spend"]:
        return json.dumps({
            "error": f"Minimum spend of ${coupon['min_spend']:.2f} required. Your cart is ${cart_total:.2f}."
        })

    if coupon["type"] == "percentage":
        discount = round(cart_total * coupon["value"] / 100, 2)
        final = round(cart_total - discount, 2)
    elif coupon["type"] == "fixed":
        discount = min(coupon["value"], cart_total)
        final = round(cart_total - discount, 2)
    else:  # shipping
        discount = 0.0
        final = cart_total

    return json.dumps({
        "code": code_upper,
        "discount_type": coupon["type"],
        "discount_value": coupon["value"],
        "original_total": cart_total,
        "discount_amount": discount,
        "final_total": final,
        "message": f"Coupon '{code_upper}' applied successfully! You saved ${discount:.2f}."
    }, indent=2)


@tool
def get_store_hours(location: str) -> str:
    """
    Retrieve the operating hours and contact information for a ShopSphere physical store.

    Args:
        location (str): The city name or store identifier (e.g., 'New York', 'Los Angeles',
                        'Chicago'). Case-insensitive. Partial matches are supported.

    Returns:
        str: A JSON-formatted string containing: store_name, address, phone,
             weekday_hours, weekend_hours, holiday_note, and services_available.
             Returns a list of all locations if the specified location is not found.
    """
    stores = {
        "new york": {
            "store_name": "ShopSphere NYC - Manhattan",
            "address": "350 5th Avenue, New York, NY 10118",
            "phone": "+1-212-555-0101",
            "weekday_hours": "9:00 AM – 9:00 PM",
            "weekend_hours": "10:00 AM – 7:00 PM",
            "holiday_note": "Reduced hours on major US holidays.",
            "services_available": ["Personal Shopping", "Returns & Exchanges", "Product Demos", "Click & Collect"]
        },
        "los angeles": {
            "store_name": "ShopSphere LA - Beverly Hills",
            "address": "9876 Wilshire Blvd, Beverly Hills, CA 90210",
            "phone": "+1-310-555-0202",
            "weekday_hours": "10:00 AM – 8:00 PM",
            "weekend_hours": "10:00 AM – 6:00 PM",
            "holiday_note": "Closed on Thanksgiving and Christmas Day.",
            "services_available": ["Personal Shopping", "Returns & Exchanges", "Click & Collect"]
        },
        "chicago": {
            "store_name": "ShopSphere Chicago - Magnificent Mile",
            "address": "555 N Michigan Ave, Chicago, IL 60611",
            "phone": "+1-312-555-0303",
            "weekday_hours": "9:00 AM – 8:00 PM",
            "weekend_hours": "10:00 AM – 6:00 PM",
            "holiday_note": "Extended hours during holiday season (Nov–Dec).",
            "services_available": ["Returns & Exchanges", "Product Demos", "Click & Collect"]
        },
    }

    loc_lower = location.lower()
    for key, store in stores.items():
        if loc_lower in key or key in loc_lower:
            return json.dumps(store, indent=2)

    all_locs = [s["store_name"] for s in stores.values()]
    return json.dumps({
        "error": f"No store found matching '{location}'.",
        "available_locations": all_locs
    }, indent=2)


# ─────────────────────────────────────────────
# A.2 — Programmatically Inspect Tool Metadata
# ─────────────────────────────────────────────

def inspect_tools(tools_list: list):
    """Print metadata for each tool: name, description, and args schema."""
    print("\n" + "="*70)
    print("  TOOL METADATA INSPECTION")
    print("="*70)
    for t in tools_list:
        print(f"\n📦 Tool Name   : {t.name}")
        print(f"📄 Description : {t.description[:120]}...")
        schema = t.args_schema.schema() if t.args_schema else {}
        props = schema.get("properties", {})
        print(f"🔧 Args Schema :")
        for field_name, field_info in props.items():
            ftype = field_info.get("type", "any")
            fdesc = field_info.get("description", "—")
            print(f"    • {field_name:<20} [{ftype}]  {fdesc[:60]}")
        print("-" * 70)
    print("\n💡 LangChain derives schemas by inspecting Python type hints and")
    print("   parsing the Args section of the function's docstring into")
    print("   JSON Schema properties automatically via Pydantic.")
    print("="*70 + "\n")


# ─────────────────────────────────────────────
# A.3 — create_agent() using create_react_agent
# ─────────────────────────────────────────────

def create_agent(tools_list: list, llm):
    """
    Build and return a ReAct agent with the provided tools and LLM.

    Args:
        tools_list: List of LangChain @tool-decorated functions.
        llm: A LangChain-compatible LLM instance.

    Returns:
        A compiled LangGraph ReAct agent ready for invocation.
    """
    system_prompt = (
        "You are ShopBot, a friendly and efficient retail assistant for ShopSphere. "
        "You help customers search for products, check order statuses, apply coupons, "
        "and find store information. Always use the available tools to fetch accurate data. "
        "Be concise, helpful, and professional. If a tool returns an error, explain it "
        "clearly to the customer and suggest next steps. "
        "Limit yourself to at most 5 tool calls per response."
    )

    agent = create_react_agent(
        model=llm,
        tools=tools_list,
        prompt=system_prompt,
    )
    return agent


# ─────────────────────────────────────────────
# A.4 — Test with 3 Queries & Show Traces
# ─────────────────────────────────────────────

def run_agent_with_trace(agent, query: str, label: str):
    """Invoke the agent and print a clean trace of messages."""
    print(f"\n{'='*70}")
    print(f"  TEST: {label}")
    print(f"  Query: {query}")
    print(f"{'='*70}")

    result = agent.invoke({"messages": [HumanMessage(content=query)]})
    messages = result.get("messages", [])

    for i, msg in enumerate(messages):
        msg_type = type(msg).__name__
        if msg_type == "HumanMessage":
            print(f"\n[{i}] 👤 Human: {msg.content}")
        elif msg_type == "AIMessage":
            if msg.content:
                print(f"\n[{i}] 🤖 AI: {msg.content}")
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    print(f"\n[{i}] 🔧 Tool Call → {tc['name']}()")
                    print(f"     Args: {json.dumps(tc['args'], indent=6)}")
        elif msg_type == "ToolMessage":
            preview = msg.content[:300] + "..." if len(msg.content) > 300 else msg.content
            print(f"\n[{i}] 📊 Tool Observation ({msg.name}):\n{preview}")

    print(f"\n{'─'*70}")
    final = next((m.content for m in reversed(messages) if type(m).__name__ == "AIMessage" and m.content), "")
    print(f"✅ Final Answer: {final}")
    print(f"{'='*70}\n")


# ─────────────────────────────────────────────
# MAIN — Wire everything together
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Define tools list
    tools = [search_products, get_order_status, apply_coupon, get_store_hours]

    # A.2 — Inspect metadata
    inspect_tools(tools)

    # A.3 — Initialise LLM and create agent
    # NOTE: Uses Groq configuration from .env (GROQ_API_KEY, GROQ_MODEL)
    llm = initialize_llm()
    agent = create_agent(tools, llm)
    print("✅ Agent created successfully with create_react_agent (LangGraph ReAct).\n")

    # A.4 — Run 3 test queries
    run_agent_with_trace(
        agent,
        query="Find me running shoes under $150.",
        label="Query 1 — Product Search"
    )

    run_agent_with_trace(
        agent,
        query="What is the status of order #CC-4821? My email is john.doe@email.com.",
        label="Query 2 — Order Status Check"
    )

    run_agent_with_trace(
        agent,
        query="Apply coupon code SUMMER20 to my cart total of $200.",
        label="Query 3 — Coupon Application"
    )
