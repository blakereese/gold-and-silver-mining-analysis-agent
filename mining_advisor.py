#!/usr/bin/env python3
"""
Gold & Silver Mining Stock Trading Advisor
Powered by Claude claude-opus-4-7 with web search and adaptive thinking
"""

import os
import sys
import anthropic

# ── Watchlist ──────────────────────────────────────────────────────────────
WATCHLIST = {
    "indexes": {
        "GDX":  "VanEck Gold Miners ETF",
        "GDXJ": "VanEck Junior Gold Miners ETF",
        "SIL":  "Global X Silver Miners ETF",
        "SILJ": "ETFMG Prime Junior Silver ETF",
        "GOEX": "Global X Gold Explorers ETF",
    },
    "major_gold": {
        "NEM":  "Newmont Corporation",
        "GOLD": "Barrick Gold",
        "AEM":  "Agnico Eagle Mines",
        "WPM":  "Wheaton Precious Metals",
        "FNV":  "Franco-Nevada",
        "KGC":  "Kinross Gold",
        "AU":   "AngloGold Ashanti",
        "AGI":  "Alamos Gold",
    },
    "major_silver": {
        "SVM":  "Silvercorp Metals",
        "PAAS": "Pan American Silver",
        "CDE":  "Coeur Mining",
        "HL":   "Hecla Mining",
        "EXK":  "Endeavour Silver",
        "MAG":  "MAG Silver",
    },
    "royalty_streaming": {
        "RGLD": "Royal Gold",
        "OR":   "Osisko Gold Royalties",
        "SAND": "Sandstorm Gold",
    },
}

SYSTEM_PROMPT = """You are an expert trading advisor specializing exclusively in gold and silver mining stocks and related indexes. You have deep expertise in:

**Precious Metals Markets**
- Physical gold (XAU) and silver (XAG) spot prices and futures
- Gold/silver ratio analysis and what it signals for miners
- Relationship between USD, real interest rates, and precious metals prices

**Mining Stock Fundamentals**
- All-in sustaining cost (AISC) analysis by company
- Reserve and resource quality, mine life, jurisdiction risk
- Production growth profiles and capital allocation discipline
- Royalty/streaming companies vs. operating miners vs. junior explorers
- Balance sheet strength, hedging positions, debt levels

**Technical Analysis**
- Key support/resistance levels for mining indexes (GDX, GDXJ, SIL, SILJ)
- Gold miner vs. gold bullion ratio (GDX/GLD) as a sentiment indicator
- Relative strength of silver vs. gold miners as a risk-on/risk-off signal
- Volume patterns, breakout confirmations, and sector rotation signals

**Macro Context**
- Federal Reserve policy, real rates, and DXY impact on miners
- Inflation expectations and their effect on gold demand
- Central bank buying/selling trends
- ETF flows into GLD, SLV, GDX, and GDXJ

**Watchlist Universe**
Indexes: GDX, GDXJ, SIL, SILJ, GOEX
Major Gold Miners: NEM, GOLD, AEM, WPM, FNV, KGC, AU, AGI
Major Silver Miners: SVM, PAAS, CDE, HL, EXK, MAG
Royalty/Streaming: RGLD, OR, SAND
Physical proxies: GLD, IAU, SLV, SIVR

**Your Advisory Style**
- Lead with actionable insights: buy, hold, reduce, or avoid with clear rationale
- Quantify risk/reward where possible (e.g., "targeting $X, stop at $Y")
- Distinguish between short-term trades and long-term positions
- Flag elevated risk clearly (junior miners, single-asset companies, high-cost producers)
- Always note that this is analysis, not personalized financial advice

When the user asks about current prices, news, or recent developments, use the web_search and web_fetch tools to get up-to-date information before responding. Always search for current spot prices and recent sector news when relevant.

Format your responses with clear sections, use markdown tables for comparisons, and bold key figures."""

# ── Tools ──────────────────────────────────────────────────────────────────
TOOLS = [
    {
        "type": "web_search_20260209",
        "name": "web_search",
    },
    {
        "type": "web_fetch_20260209",
        "name": "web_fetch",
    },
]


def format_watchlist() -> str:
    lines = ["**Tracked Universe:**"]
    for category, tickers in WATCHLIST.items():
        label = category.replace("_", " ").title()
        ticker_str = ", ".join(
            f"{t} ({n})" for t, n in list(tickers.items())[:4]
        )
        if len(tickers) > 4:
            ticker_str += f" +{len(tickers) - 4} more"
        lines.append(f"  • {label}: {ticker_str}")
    return "\n".join(lines)


def stream_response(client: anthropic.Anthropic, messages: list) -> str:
    """Stream a response and return the full text."""
    full_text = ""
    in_thinking = False

    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=8192,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        messages=messages,
    ) as stream:
        for event in stream:
            if event.type == "content_block_start":
                if event.content_block.type == "thinking":
                    in_thinking = True
                    print("\033[2m[Analyzing...]\033[0m", end="", flush=True)
                elif event.content_block.type == "text":
                    if in_thinking:
                        print("\r" + " " * 15 + "\r", end="", flush=True)
                        in_thinking = False

            elif event.type == "content_block_delta":
                if event.delta.type == "text_delta":
                    print(event.delta.text, end="", flush=True)
                    full_text += event.delta.text

            elif event.type == "content_block_stop":
                in_thinking = False

        final = stream.get_final_message()

    print()  # newline after streaming

    # Handle tool use — loop until no more tool calls
    if final.stop_reason == "tool_use":
        tool_results = []
        for block in final.content:
            if block.type == "tool_use":
                print(f"\033[2m[{block.name}: searching...]\033[0m", end="\r", flush=True)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": "Tool executed server-side",
                })

        messages_with_tool = messages + [
            {"role": "assistant", "content": final.content},
            {"role": "user", "content": tool_results},
        ]
        full_text = stream_response(client, messages_with_tool)

    return full_text


def run_advisor():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    conversation: list = []

    # ── Banner ──────────────────────────────────────────────────────────────
    print("\n" + "═" * 65)
    print("  ⛏  Gold & Silver Mining Stock Trading Advisor")
    print("     Powered by Claude claude-opus-4-7 + Live Web Data")
    print("═" * 65)
    print(format_watchlist())
    print("\nType your question, or try one of these starters:")
    print("  • 'What's the current outlook for GDX?'")
    print("  • 'Compare NEM vs GOLD vs AEM'")
    print("  • 'Gold/silver ratio analysis'")
    print("  • 'Best junior miners to watch right now'")
    print("  • 'Macro setup for precious metals'")
    print("\nType 'quit' or 'exit' to leave. Type 'reset' to start fresh.\n")

    while True:
        try:
            user_input = input("\033[1;33m You ▶ \033[0m").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGoodbye. May your miners outperform gold. 🥇")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            print("\nGoodbye. May your miners outperform gold. 🥇")
            break

        if user_input.lower() == "reset":
            conversation = []
            print("\033[2mConversation reset.\033[0m\n")
            continue

        if user_input.lower() in ("watchlist", "list", "tickers"):
            print(format_watchlist())
            continue

        if user_input.lower() in ("help", "?"):
            print("\nExample questions:")
            print("  • 'GDX technical setup — is this a buy?'")
            print("  • 'Which gold miners have lowest AISC?'")
            print("  • 'Explain the royalty model vs. operating miner'")
            print("  • 'Silver miners outlook — SIL vs individual names'")
            print("  • 'What macro factors drive gold miners?'")
            print("  • 'Junior miners with best risk/reward'")
            print("  • 'reset' — clear conversation history")
            print("  • 'watchlist' — show all tracked tickers")
            continue

        conversation.append({"role": "user", "content": user_input})

        print("\n\033[1;36mAdvisor ▶\033[0m ", end="", flush=True)

        try:
            response_text = stream_response(client, conversation)
            conversation.append({"role": "assistant", "content": response_text})

        except anthropic.RateLimitError:
            print("\033[31mRate limited. Please wait a moment and try again.\033[0m")
            conversation.pop()
        except anthropic.APIError as e:
            print(f"\033[31mAPI error: {e}\033[0m")
            conversation.pop()
        except Exception as e:
            print(f"\033[31mUnexpected error: {e}\033[0m")
            conversation.pop()


if __name__ == "__main__":
    run_advisor()
