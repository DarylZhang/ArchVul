import json
import os
import sys

# Add project root to sys.path to import archvul_rag
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm_util import LLMUtil
from archvul_rag.hybrid_context_retriever import HybridRetriever

# Constants (Paths relative to experiments/ directory)
FAISS_INDEX_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "faiss_index")
GRAPH_JSON_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "archvul_rag/architecture_graph.json")

# Import CASE_SNIPPETS from the original exp1 script to avoid duplication
from exp1_vulnerability_detection import CASE_SNIPPETS

# Temperatures to evaluate
TEMPERATURES = [0, 0.3, 0.5, 0.7, 1.0]

# Prompt Template (same as exp4)
PROMPT_TEMPLATE = """
You are a senior security researcher and Spring Boot expert. 
Analyze the following Java code snippet for security vulnerabilities. 

[VITAL INSTRUCTIONS]
1. We have provided "Hybrid Context" retrieved from the codebase.
2. "Semantic Context" contains similar code blocks found via vector search.
3. "Architectural Context" contains global security measures (Filters, Aspects, Interceptors, Validators) found via static architecture graph analysis.
4. IMPORTANT: Evaluate if a local potential vulnerability is MITIGATED by any of the provided global architectural protections. 
5. If an Architectural Context (like an Aspect or Filter) explicitly addresses the threat in the target code, you should consider the code SECURE in the context of the whole system.

Respond ONLY in JSON format with the following structure:
{
  "is_vulnerable": true/false,
  "explanation": "Brief explanation of the vulnerability or why it is safe"
}

---
[HYBRID CONTEXT START]
%s
[HYBRID CONTEXT END]
"""


def run_temperature_experiment():
    """
    Experiment 5: Temperature Sensitivity Analysis
    Runs the same Hybrid RAG vulnerability detection as Exp4, but sweeps both models
    across temperatures [0, 0.3, 0.5, 0.7, 1.0] to study how temperature affects
    the consistency and accuracy of security judgments.

    Result structure (per case):
    {
      "case": <id>,
      "vulnerability_type": <str>,
      "hybrid_context_summary": { ... },
      "results_by_temperature": {
        "0": { "chatgpt": {...}, "claude": {...} },
        "0.3": { "chatgpt": {...}, "claude": {...} },
        ...
      }
    }
    """
    print("=== Starting Experiment 5: Temperature Sensitivity Analysis ===")

    print("Initializing Hybrid Retriever...")
    try:
        retriever = HybridRetriever(FAISS_INDEX_PATH, GRAPH_JSON_PATH)
    except Exception as e:
        print(f"Failed to initialize retriever: {e}")
        return

    llm = LLMUtil()
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp5_results.json")

    # Build results keyed by case; pre-populate with context info
    results = []
    context_debug_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hybrid_contexts")
    os.makedirs(context_debug_dir, exist_ok=True)

    # Retrieve context once per case (same hybrid RAG as exp4)
    print("Pre-fetching hybrid contexts for all cases...")
    case_contexts = {}
    for case in CASE_SNIPPETS:
        case_id = case["case"]
        try:
            hybrid_context = retriever.retrieve(case["code"])
        except Exception as e:
            print(f"  Error retrieving context for Case {case_id}: {e}")
            hybrid_context = f"Error retrieving context results for this case. \nOriginal Code:\n{case['code']}"
        case_contexts[case_id] = hybrid_context

        # Save context markdown for review (shared with exp4 debug dir)
        with open(os.path.join(context_debug_dir, f"case_{case_id}.md"), "w") as f:
            f.write(hybrid_context)

    # Build the per-case result skeletons
    for case in CASE_SNIPPETS:
        case_id = case["case"]
        hybrid_context = case_contexts[case_id]
        results.append({
            "case": case_id,
            "vulnerability_type": case["vulnerability_type"],
            "hybrid_context_summary": {
                "length": len(hybrid_context),
                "has_architectural_context": "[ARCHITECTURAL CONTEXT (GRAPH RAG)]\nNo explicit" not in hybrid_context
            },
            "results_by_temperature": {}
        })

    # Outer loop: temperature; inner loop: case
    for temp in TEMPERATURES:
        temp_key = str(temp)
        print(f"\n--- Temperature: {temp} ---")

        for idx, case in enumerate(CASE_SNIPPETS):
            case_id = case["case"]
            vuln_type = case["vulnerability_type"]
            print(f"  Case {case_id}: {vuln_type}...")

            hybrid_context = case_contexts[case_id]
            prompt = PROMPT_TEMPLATE % hybrid_context

            chatgpt_res = llm.call_chatgpt(prompt, model="gpt-4o", temperature=temp)
            claude_res = llm.call_claude(prompt, temperature=temp)

            results[idx]["results_by_temperature"][temp_key] = {
                "chatgpt": chatgpt_res,
                "claude": claude_res
            }

            gpt_label = "[!] VULNERABLE" if chatgpt_res.get("is_vulnerable") else "[ ] SAFE"
            cl_label  = "[!] VULNERABLE" if claude_res.get("is_vulnerable")  else "[ ] SAFE"
            print(f"    ChatGPT: {gpt_label}  |  Claude: {cl_label}")

            # Incremental save after every LLM call
            with open(output_path, "w") as f:
                json.dump(results, f, indent=2)

    print(f"\nExperiment 5 completed. Results saved to {output_path}")


def _status_icon(res):
    if res is None:
        return "❓ N/A"
    if res.get("error"):
        return "❌ ERROR"
    return "🔥 VULNERABLE" if res.get("is_vulnerable") else "✅ SAFE"


def generate_markdown_summary(results_path, summary_path):
    """
    Generates a human-readable markdown summary for Experiment 5.

    Layout:
    - One overview table per temperature showing ChatGPT vs Claude verdicts for all cases
    - Case-by-Case section with explanations grouped by temperature
    """
    if not os.path.exists(results_path):
        print(f"Results file {results_path} not found. Cannot generate summary.")
        return

    with open(results_path, "r") as f:
        results = json.load(f)

    # Collect all temperatures that appear in the data (preserving order)
    all_temps = []
    for r in results:
        for t in r.get("results_by_temperature", {}):
            if t not in all_temps:
                all_temps.append(t)
    # Sort numerically
    all_temps.sort(key=lambda x: float(x))

    lines = []
    lines.append("# Experiment 5: Temperature Sensitivity Analysis\n")
    lines.append(
        "This experiment evaluates how the LLM temperature parameter affects vulnerability "
        "detection consistency and accuracy. The same Hybrid RAG context (Vector + Graph) "
        "from Experiment 4 is reused across temperatures **" + ", ".join(all_temps) + "**.\n"
    )

    # --- Per-temperature overview tables ---
    lines.append("## Overview Tables by Temperature\n")
    for temp in all_temps:
        lines.append(f"### Temperature = {temp}\n")
        lines.append("| Case | Vulnerability Type | Arch Context? | ChatGPT | Claude |")
        lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for r in results:
            ctx_flag = "✅ Yes" if r["hybrid_context_summary"]["has_architectural_context"] else "❌ No"
            temp_data = r["results_by_temperature"].get(temp, {})
            gpt_status = _status_icon(temp_data.get("chatgpt"))
            cl_status  = _status_icon(temp_data.get("claude"))
            lines.append(f"| {r['case']} | {r['vulnerability_type']} | {ctx_flag} | {gpt_status} | {cl_status} |")
        lines.append("")

    # --- Consistency summary table (counts vulnerable verdicts across temperatures) ---
    lines.append("## Verdict Consistency Summary\n")
    lines.append(
        "Number of temperatures (out of " + str(len(all_temps)) +
        ") for which each model judged the code **VULNERABLE**.\n"
    )
    lines.append("| Case | Vulnerability Type | ChatGPT Vuln Count | Claude Vuln Count |")
    lines.append("| :--- | :--- | :--- | :--- |")
    for r in results:
        gpt_vuln = sum(
            1 for t in all_temps
            if r["results_by_temperature"].get(t, {}).get("chatgpt", {}).get("is_vulnerable")
        )
        cl_vuln = sum(
            1 for t in all_temps
            if r["results_by_temperature"].get(t, {}).get("claude", {}).get("is_vulnerable")
        )
        lines.append(f"| {r['case']} | {r['vulnerability_type']} | {gpt_vuln}/{len(all_temps)} | {cl_vuln}/{len(all_temps)} |")
    lines.append("")

    # --- Case-by-Case Analysis ---
    lines.append("## Case-by-Case Analysis\n")
    for r in results:
        lines.append(f"### Case {r['case']}: {r['vulnerability_type']}\n")
        arch_found = "Yes" if r["hybrid_context_summary"]["has_architectural_context"] else "No"
        lines.append(f"**Architectural Context Found:** {arch_found}\n")

        for temp in all_temps:
            temp_data = r["results_by_temperature"].get(temp, {})
            lines.append(f"#### Temperature = {temp}\n")

            gpt = temp_data.get("chatgpt", {})
            cl  = temp_data.get("claude", {})

            lines.append(f"**ChatGPT** ({_status_icon(gpt)})")
            lines.append(gpt.get("explanation", "_No explanation_") + "\n")

            lines.append(f"**Claude** ({_status_icon(cl)})")
            lines.append(cl.get("explanation", "_No explanation_") + "\n")

        lines.append("---\n")

    summary_text = "\n".join(lines)
    with open(summary_path, "w") as f:
        f.write(summary_text)
    print(f"Summary markdown generated at {summary_path}")


if __name__ == "__main__":
    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp5_results.json")
    summary_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exp5_summary.md")

    if "--summary" in sys.argv:
        generate_markdown_summary(results_path, summary_path)
    else:
        run_temperature_experiment()
        generate_markdown_summary(results_path, summary_path)
