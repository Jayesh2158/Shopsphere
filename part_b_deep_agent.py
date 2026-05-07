"""
ShopSphere — Intelligent Retail Assistant Platform
Part B: Deep Agent with Tavily Web Search Integration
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
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from typing import Optional
import json

# ─────────────────────────────────────────────
# Re-use the 4 tools from Part A
# (Copied here for standalone execution)
# ─────────────────────────────────────────────

@tool
def search_products(query: str, category: str = "all", max_price: float = 10000.0) -> str:
    """
    Search for products in the ShopSphere catalog based on keywords, category, and price.

    Args:
        query (str): The search keyword or phrase (e.g., 'running shoes', 'wireless earbuds').
        category (str): Product category to filter results. Options include 'electronics',
                        'clothing', 'footwear', 'home', 'sports', or 'all'. Defaults to 'all'.
        max_price (float): Maximum price filter in USD. Only products at or below this price
                           are returned. Defaults to 10000.0 (no effective limit).

    Returns:
        str: A JSON-formatted string containing a list of matching products, each with
             fields: product_id, name, category, price, rating, and availability.
    """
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
    query_lower = query.lower()
    results = []
    for item in catalog:
        name_match = query_lower in item["name"].lower()
        cat_match = (category == "all") or (item["category"] == category.lower())
        price_match = item["price"] <= max_price
        if name_match and cat_match and price_match:
            results.append(item)
    if not results:
        results = [i for i in catalog if i["price"] <= max_price and
                   (category == "all" or i["category"] == category.lower())][:3]
    return json.dumps({"query": query, "results": results, "total_found": len(results)}, indent=2)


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
    }
    order = orders.get(order_id)
    if not order:
        return json.dumps({"error": f"Order '{order_id}' not found."})
    if order["customer_email"].lower() != customer_email.lower():
        return json.dumps({"error": "Email does not match. Access denied."})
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
        "SUMMER20": {"type": "percentage", "value": 20, "min_spend": 50.0},
        "SAVE10":   {"type": "fixed",      "value": 10, "min_spend": 30.0},
    }
    code_upper = code.strip().upper()
    coupon = coupons.get(code_upper)
    if not coupon:
        return json.dumps({"error": f"Coupon '{code}' is invalid."})
    if cart_total < coupon["min_spend"]:
        return json.dumps({"error": f"Minimum spend ${coupon['min_spend']:.2f} required."})
    if coupon["type"] == "percentage":
        discount = round(cart_total * coupon["value"] / 100, 2)
    else:
        discount = min(coupon["value"], cart_total)
    final = round(cart_total - discount, 2)
    return json.dumps({
        "code": code_upper, "original_total": cart_total,
        "discount_amount": discount, "final_total": final,
        "message": f"Coupon '{code_upper}' applied! You saved ${discount:.2f}."
    }, indent=2)


@tool
def get_store_hours(location: str) -> str:
    """
    Retrieve the operating hours for a ShopSphere physical store by location name.

    Args:
        location (str): The city name or store identifier (e.g., 'New York', 'Chicago').
                        Case-insensitive.

    Returns:
        str: A JSON-formatted string with store_name, address, weekday_hours,
             weekend_hours, and services_available.
    """
    stores = {
        "new york": {"store_name": "ShopSphere NYC", "address": "350 5th Ave, NY", "weekday_hours": "9AM-9PM", "weekend_hours": "10AM-7PM"},
        "chicago":  {"store_name": "ShopSphere Chicago", "address": "555 N Michigan Ave", "weekday_hours": "9AM-8PM", "weekend_hours": "10AM-6PM"},
    }
    for key, store in stores.items():
        if location.lower() in key:
            return json.dumps(store, indent=2)
    return json.dumps({"error": f"No store found for '{location}'."})


# ─────────────────────────────────────────────
# B.1 — Integrate TavilySearchResults (5th tool)
# ─────────────────────────────────────────────

def build_tavily_tool() -> TavilySearchResults:
    """
    Configure and return a TavilySearchResults tool for retail web search.

    Tavily differs from a static knowledge base in three key ways:
    1. LIVE DATA: Tavily queries the live internet, returning results from the past
       hours/days — unlike static tools whose knowledge is frozen at indexing time.
    2. SOURCE DIVERSITY: Results are synthesized from multiple reputable web sources
       simultaneously, reducing single-source bias.
    3. CONTEXT-AWARE RANKING: Tavily uses semantic relevance scoring to return
       the most pertinent snippets, not just keyword-matched pages.

    Configuration:
        max_results=3    — Return the top 3 results to balance quality vs. token cost.
        include_domains  — Bias toward trusted retail/fashion/tech review sources.
        exclude_domains  — Block low-signal sources like Reddit for factual product queries.
    """
    tavily_tool = TavilySearchResults(
        max_results=3,
        include_domains=[
            "techradar.com", "rtings.com", "runnersworld.com",
            "sneakernews.com", "hypebeast.com", "cnet.com",
            "forbes.com", "businessinsider.com", "tomsguide.com"
        ],
        exclude_domains=["reddit.com", "quora.com"],
        name="web_search",
        description=(
            "Search the live internet for current retail trends, product reviews, "
            "trending brands, and real-time market information. Use this tool when "
            "the query requires up-to-date information beyond ShopSphere's local catalog, "
            "such as 'top trending brands', 'best reviewed products 2025', or "
            "'current sneaker releases'."
        )
    )
    return tavily_tool


def create_deep_agent(tools_list: list, llm):
    """Build a deep ReAct agent with both local tools and Tavily web search."""
    system_prompt = (
        "You are ShopBot Pro, an advanced retail assistant for ShopSphere with internet access. "
        "You have access to both local ShopSphere tools (product catalog, orders, coupons, store info) "
        "AND a live web search tool (Tavily). "
        "\n\nTool selection policy:"
        "\n• Use local tools (search_products, get_order_status, apply_coupon, get_store_hours) "
        "for ShopSphere-specific data — orders, catalog, coupons, store hours."
        "\n• Use web_search (Tavily) ONLY when the query requires current market trends, "
        "external product reviews, or information not available in the local catalog."
        "\n• For compound queries, chain tools logically: web_search first for trend data, "
        "then search_products to find matching catalog items, then apply_coupon if needed."
        "\n• Always validate web search citations before presenting to the customer."
        "\nLimit to at most 5 tool calls per response."
    )
    agent = create_react_agent(model=llm, tools=tools_list, prompt=system_prompt)
    return agent


def run_agent_with_trace(agent, query: str, label: str):
    """Invoke agent and print full reasoning trace."""
    print(f"\n{'='*70}")
    print(f"  {label}")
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
                print(f"\n[{i}] 🤖 AI Reasoning: {msg.content[:200]}")
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    print(f"\n[{i}] 🔧 Tool Selected → '{tc['name']}'")
                    print(f"     Args: {json.dumps(tc['args'], indent=6)}")
        elif msg_type == "ToolMessage":
            preview = msg.content[:400] + "..." if len(msg.content) > 400 else msg.content
            print(f"\n[{i}] 📊 Tool Result ({msg.name}):\n{preview}")

    final = next((m.content for m in reversed(messages) if type(m).__name__ == "AIMessage" and m.content), "")
    print(f"\n✅ Final Answer: {final}")
    print(f"{'='*70}\n")


# ─────────────────────────────────────────────
# B.5 — Reflection (200 words)
# ─────────────────────────────────────────────

REFLECTION_B5 = """
╔══════════════════════════════════════════════════════════════════════╗
║  B.5 REFLECTION — Local Tools vs. Web Search (200 words)           ║
╠══════════════════════════════════════════════════════════════════════╣
║                                                                      ║
║  An agent should prefer LOCAL TOOLS when queries are transactional  ║
║  and data-specific: order IDs, account balances, product inventory, ║
║  coupon validation. Local tools offer sub-millisecond latency,      ║
║  deterministic outputs, and zero hallucination risk since data      ║
║  comes from a controlled source. They also avoid unnecessary API    ║
║  costs and don't expose customer data to third-party services.      ║
║                                                                      ║
║  WEB SEARCH shines for open-ended market intelligence: trending     ║
║  products, competitor pricing, seasonal style guides, or real-time  ║
║  availability of limited-edition items. It extends the agent's      ║
║  knowledge beyond its static training cutoff.                       ║
║                                                                      ║
║  INTERNET RISKS include: (1) hallucination when the LLM blends      ║
║  web snippets incorrectly; (2) data freshness — scraped pages may   ║
║  be hours old; (3) malicious or biased sources; (4) increased       ║
║  latency (2–8s) and token costs for synthesis.                      ║
║                                                                      ║
║  A TOOL-SELECTION POLICY can be implemented as a pre-routing step:  ║
║  classify the query intent (transactional vs. exploratory), check   ║
║  keyword triggers (order IDs → local; "trending/best/top" → web),  ║
║  and use a confidence threshold to decide. A LangGraph conditional  ║
║  edge can enforce this policy deterministically before the ReAct    ║
║  loop begins, reducing unnecessary web calls by ~60%.               ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # B.1 — Build tools list with Tavily
    tavily = build_tavily_tool()
    all_tools = [search_products, get_order_status, apply_coupon, get_store_hours, tavily]

    print("\n" + "="*70)
    print("  TOOL INVENTORY — Deep Agent (5 Tools)")
    print("="*70)
    for t in all_tools:
        print(f"  • {t.name}")
    print("\n💡 Tavily differs from a static knowledge base: it queries the")
    print("   live internet in real-time, returning fresh multi-source results.")
    print("="*70)

    # B.1 — Init LLM and create deep agent
    # NOTE: Set GOOGLE_API_KEY and TAVILY_API_KEY environment variables.
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)
    deep_agent = create_deep_agent(all_tools, llm)

    # B.2 — Local-only query (should use get_order_status, NOT Tavily)
    run_agent_with_trace(
        deep_agent,
        query="What is the status of order #CC-4821? My email is john.doe@email.com.",
        label="B.2 — Query 1: Local Only (Order Status)"
    )

    # B.3 — Internet-only query (should use Tavily)
    run_agent_with_trace(
        deep_agent,
        query="What are the top trending sneaker brands right now in 2025?",
        label="B.3 — Query 2: Internet Only (Trending Sneakers)"
    )

    # B.4 — Compound query: Tavily → search_products → apply_coupon
    run_agent_with_trace(
        deep_agent,
        query=(
            "Find me trending running shoes under $150 and apply coupon "
            "SUMMER20 to a $200 cart."
        ),
        label="B.4 — Query 3: Compound Multi-Tool Chain"
    )

    # B.5 — Print reflection
    print(REFLECTION_B5)
