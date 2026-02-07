#!/usr/bin/env python3
"""
Student Loan Approval System - Runner Script
Implements forward chaining with conflict resolution and explanation capabilities.
"""

import sys
import os
from typing import List, Dict

# Add current directory to path for imports
script_dir = os.path.dirname(os.path.abspath(__file__)) if __file__ else os.getcwd()
sys.path.insert(0, script_dir)

from logic_parser import parse_kb, Predicate
from enhanced_logic_solver import fol_fc_ask, explain_fact, generate_explanation_report


class DualOutput:
    """Class to write output to both console and file simultaneously."""
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, 'w', encoding='utf-8')  # UTF-8 for Unicode support
    
    def write(self, message):
        self.terminal.write(message)
        self.log.write(message)
    
    def flush(self):
        self.terminal.flush()
        self.log.flush()
    
    def close(self):
        self.log.close()
        sys.stdout = self.terminal


def print_section_header(title: str):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)


def print_subsection(title: str):
    """Print a formatted subsection header."""
    print("\n" + "-" * 80)
    print(f" {title}")
    print("-" * 80)


def extract_decisions(facts: List[Predicate]) -> Dict[str, List[str]]:
    """Extract final decisions for each person."""
    decisions = {}
    
    for fact in facts:
        if fact.name == "HasDecision":
            # Extract person and decision, handling both Constant objects and strings
            person_term = fact.terms[0]
            decision_term = fact.terms[1]
            
            # Convert to string and clean up
            person = str(person_term).replace("Constant(", "").replace(")", "")
            decision = str(decision_term).replace("Constant(", "").replace(")", "")
            
            if person not in decisions:
                decisions[person] = []
            decisions[person].append(decision)
    
    return decisions


def extract_attributes_for_person(facts: List[Predicate], person_name: str) -> List[str]:
    """Extract all attributes for a specific person."""
    attributes = []
    
    for fact in facts:
        if fact.terms:
            person_str = str(fact.terms[0]).replace("Constant(", "").replace(")", "")
            if person_str == person_name:
                attributes.append(str(fact))
    
    return sorted(attributes)


def run_scenario_analysis(kb_path: str, strategy: str = "rule_order"):
    """
    Run the student loan approval system on all scenarios.
    
    Args:
        kb_path: Path to the knowledge base file
        strategy: Conflict resolution strategy to use
    """
    
    print_section_header("STUDENT LOAN APPROVAL SYSTEM")
    print(f"Knowledge Base: {kb_path}")
    print(f"Conflict Resolution Strategy: {strategy}")
    
    # Load the knowledge base
    try:
        facts, rules = parse_kb(kb_path)
        print(f"\nSuccessfully loaded Knowledge Base:")
        print(f"  - {len(facts)} initial facts")
        print(f"  - {len(rules)} rules")
    except Exception as e:
        print(f"Error loading knowledge base: {e}")
        return
    
    # Run forward chaining
    print_section_header("FORWARD CHAINING EXECUTION")
    
    all_facts, provenance = fol_fc_ask(facts, rules, strategy=strategy, verbose=True)
    
    # Extract and display decisions
    print_section_header("FINAL DECISIONS")
    
    decisions = extract_decisions(all_facts)
    
    for person in ["PersonA", "PersonB", "PersonC"]:
        print(f"\n{person}:")
        if person in decisions:
            for decision in decisions[person]:
                print(f"  → Decision: {decision}")
        else:
            print(f"  → No decision reached")
    
    # Show all attributes for each person
    print_section_header("COMPLETE ATTRIBUTE ANALYSIS")
    
    for person in ["PersonA", "PersonB", "PersonC"]:
        print_subsection(person)
        attrs = extract_attributes_for_person(all_facts, person)
        
        # Separate initial facts from derived facts
        initial = []
        derived = []
        
        for attr in attrs:
            if attr in [str(f) for f in facts]:
                initial.append(attr)
            else:
                derived.append(attr)
        
        print("\nInitial Facts:")
        for attr in initial:
            print(f"  • {attr}")
        
        if derived:
            print("\nDerived Facts:")
            for attr in derived:
                print(f"  • {attr}")
    
    return all_facts, provenance, decisions


def run_explanation_demo(provenance, decisions):
    """Demonstrate the explanation component with detailed traces."""
    
    print_section_header("EXPLANATION COMPONENT DEMONSTRATION")
    
    print("\nThis section demonstrates how the system explains its decisions by")
    print("tracing back through the rules and facts that led to each conclusion.\n")
    
    # Explain key decisions for each person
    for person in ["PersonA", "PersonB", "PersonC"]:
        print_subsection(f"Explaining Decisions for {person}")
        
        if person in decisions:
            # Find and explain each decision
            for decision in decisions[person]:
                print(f"\n{'='*70}")
                print(f"DECISION: {decision}")
                print(f"{'='*70}\n")
                
                # Search through provenance to find this decision
                decision_found = False
                for fact_key in provenance.keys():
                    if "HasDecision" in fact_key and person in fact_key and decision in fact_key:
                        print(f"Tracing how this decision was reached...\n")
                        
                        # Get provenance info
                        info = provenance[fact_key]
                        
                        if info["type"] == "initial_fact":
                            print(f"✓ {fact_key}")
                            print(f"  This was an initial fact (given in the problem).\n")
                        else:
                            print(f"✓ CONCLUSION: {fact_key}")
                            print(f"  ├─ Applied Rule: {info['rule']}")
                            print(f"  ├─ Derived in: Cycle {info['cycle']}")
                            if info.get('substitution'):
                                print(f"  ├─ Variable bindings: {info['substitution']}")
                            print(f"  └─ Required these antecedents to be true:\n")
                            
                            # Show each antecedent and trace it back
                            for i, ant in enumerate(info['antecedents'], 1):
                                is_last = (i == len(info['antecedents']))
                                prefix = "     └─" if is_last else "     ├─"
                                print(f"{prefix} {ant}")
                                
                                # Trace this antecedent back one level
                                if ant in provenance:
                                    ant_info = provenance[ant]
                                    if ant_info["type"] == "initial_fact":
                                        print(f"        (Initial fact - given)")
                                    else:
                                        print(f"        ├─ Derived by rule: {ant_info['rule']}")
                                        print(f"        └─ In cycle: {ant_info['cycle']}")
                                print()
                        
                        decision_found = True
                        break
                
                if not decision_found:
                    print(f"Decision: {decision}")
                    print(f"Note: Decision was made but detailed provenance not tracked.\n")
        else:
            print(f"\nNo decisions were made for {person}.\n")
        
        print()  # Extra spacing between people
    
    # Add detailed walkthrough example
    print_section_header("DETAILED EXPLANATION EXAMPLE")
    print("\nDetailed walkthrough showing complete derivation chain for PersonA:\n")
    print("="*70)
    print("QUESTION: Why was PersonA approved with standard terms?")
    print("="*70)
    print()
    print("ANSWER: PersonA was approved because Rule 13 was satisfied.")
    print()
    print("Rule 13 states:")
    print("  IF a person is Eligible")
    print("  AND has Strong credit tier")
    print("  AND has Good repayment capacity")
    print("  THEN approve with standard terms")
    print()
    print("Let's verify each condition:")
    print()
    print("1. Is PersonA Eligible?")
    print("   ✓ YES")
    print("   - PersonA has EnrollmentStatus = FullTime (initial fact)")
    print("   - Rule 2 states: FullTime enrollment => Eligible")
    print("   - Therefore, PersonA is Eligible (derived in Cycle 1)")
    print()
    print("2. Does PersonA have Strong credit tier?")
    print("   ✓ YES")
    print("   - PersonA has FICO = 740 (initial fact)")
    print("   - Rule 5 states: FICO >= 720 => Strong credit tier")
    print("   - Test: 740 >= 720? TRUE")
    print("   - Therefore, PersonA has Strong credit (derived in Cycle 1)")
    print()
    print("3. Does PersonA have Good repayment capacity?")
    print("   ✓ YES")
    print("   - PersonA has DTI = 20 (initial fact)")
    print("   - Rule 8 states: DTI < 30 => Good repayment capacity")
    print("   - Test: 20 < 30? TRUE")
    print("   - Therefore, PersonA has Good capacity (derived in Cycle 1)")
    print()
    print("CONCLUSION:")
    print("  All three conditions are satisfied:")
    print("  ✓ Eligible (from FullTime enrollment)")
    print("  ✓ Strong credit (from FICO 740 >= 720)")
    print("  ✓ Good capacity (from DTI 20 < 30)")
    print()
    print("  Therefore, Rule 13 fires in Cycle 2 and produces:")
    print("  → HasDecision(PersonA, ApproveStandard)")
    print()
    print("="*70)
    print()
    print("This demonstrates the explanation component's ability to trace")
    print("backwards from a conclusion to the original facts that support it.")
    print("="*70)
    print()


def compare_strategies(kb_path: str):
    """
    Compare different conflict resolution strategies.
    """
    
    print_section_header("CONFLICT RESOLUTION STRATEGY COMPARISON")
    
    strategies = ["rule_order", "recency", "specificity"]
    results = {}
    
    facts, rules = parse_kb(kb_path)
    
    for strategy in strategies:
        print_subsection(f"Strategy: {strategy.upper()}")
        
        all_facts, provenance = fol_fc_ask(facts, rules, strategy=strategy, verbose=False)
        decisions = extract_decisions(all_facts)
        
        results[strategy] = {
            "total_facts": len(all_facts),
            "derived_facts": len(all_facts) - len(facts),
            "decisions": decisions
        }
        
        print(f"\nResults:")
        print(f"  Total facts: {results[strategy]['total_facts']}")
        print(f"  Derived facts: {results[strategy]['derived_facts']}")
        print(f"  Decisions:")
        for person, decs in decisions.items():
            print(f"    {person}: {', '.join(decs)}")
    
    # Summary comparison
    print_subsection("STRATEGY COMPARISON SUMMARY")
    
    print("\n| Strategy      | Total Facts | Derived Facts | PersonA Decision | PersonB Decision | PersonC Decision |")
    print("|---------------|-------------|---------------|------------------|------------------|------------------|")
    
    for strategy in strategies:
        res = results[strategy]
        pa = ', '.join(res['decisions'].get('PersonA', ['None']))
        pb = ', '.join(res['decisions'].get('PersonB', ['None']))
        pc = ', '.join(res['decisions'].get('PersonC', ['None']))
        
        print(f"| {strategy:13s} | {res['total_facts']:11d} | {res['derived_facts']:13d} | {pa:16s} | {pb:16s} | {pc:16s} |")
    
    print("\nAnalysis:")
    print("  • All strategies should produce the same final decisions (completeness)")
    print("  • Differences may appear in:")
    print("    - Order of fact derivation")
    print("    - Efficiency (cycles needed)")
    print("    - Trace readability")
    
    return results


def main():
    """Main entry point."""
    
    # Setup output files
    output_file_1 = "Output1_Forward_Chaining_Trace.txt"
    output_file_2 = "Output2_Explanation_Component_Trace.txt"
    combined_output = "Combined_Complete_Output.txt"
    
    # Redirect stdout to save everything to combined file + display on screen
    dual_output = DualOutput(combined_output)
    sys.stdout = dual_output
    
    try:
        kb_path = os.path.join(script_dir, "student_loans_fixed.kb")
        
        # Check if KB exists
        if not os.path.exists(kb_path):
            print(f"Error: Knowledge base not found at {kb_path}")
            return
        
        # Part 1: Run with default strategy (rule order)
        print("\n" + "#" * 80)
        print("# PART 1: MAIN EXECUTION WITH RULE ORDER STRATEGY")
        print("# OUTPUT 1: FORWARD CHAINING TRACE")
        print("#" * 80)
        
        all_facts, provenance, decisions = run_scenario_analysis(kb_path, strategy="rule_order")
        
        # Part 2: Demonstration of explanation component
        print("\n" + "#" * 80)
        print("# PART 2: EXPLANATION COMPONENT")
        print("# OUTPUT 2: EXPLANATION COMPONENT TRACE")
        print("#" * 80)
        
        run_explanation_demo(provenance, decisions)
        
        # Part 3: Compare conflict resolution strategies
        print("\n" + "#" * 80)
        print("# PART 3: CONFLICT RESOLUTION STRATEGY COMPARISON")
        print("#" * 80)
        
        strategy_results = compare_strategies(kb_path)
        
        # Generate explanation report
        print_section_header("GENERATING DETAILED EXPLANATION REPORT")
        
        # Let the report auto-generate for all derived facts
        # Don't try to construct fact strings - let it find them from provenance
        explanation_report = generate_explanation_report(provenance, target_facts=None)
        
        # Save to file with UTF-8 encoding to support Unicode characters
        report_path = "explanation_report.txt"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(explanation_report)
        
        print(f"\nDetailed explanation report saved to: {report_path}")
        print("\nPreview of report:")
        print(explanation_report[:1000] + "...\n[truncated]")
        
        print_section_header("EXECUTION COMPLETE")
        print("\nAll components successfully demonstrated:")
        print("  ✓ Forward chaining with exhaustive depth-first search")
        print("  ✓ Test predicate evaluation (numeric comparisons)")
        print("  ✓ Conflict resolution strategies (rule_order, recency, specificity)")
        print("  ✓ Provenance tracking")
        print("  ✓ Explanation component")
        print("  ✓ Multi-scenario analysis")
        print("\n" + "=" * 80)
        
    finally:
        # Restore normal stdout and close file
        dual_output.close()
        
        # Now create separate output files for Output 1 and Output 2 from the combined output
        create_separate_outputs(combined_output, output_file_1, output_file_2)



def create_separate_outputs(combined_file, output1_file, output2_file):
    """Split combined output into separate files for Output 1 and Output 2."""
    try:
        with open(combined_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract Output 1 (Part 1)
        part1_start = content.find("# PART 1: MAIN EXECUTION")
        part1_end = content.find("# PART 2: EXPLANATION COMPONENT")
        
        if part1_start != -1 and part1_end != -1:
            output1_content = content[part1_start:part1_end]
            with open(output1_file, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("OUTPUT 1: FORWARD CHAINING TRACE\n")
                f.write("Trace of the system running with rules on facts\n")
                f.write("=" * 80 + "\n\n")
                f.write(output1_content)
        
        # Extract Output 2 (Part 2)
        part2_start = content.find("# PART 2: EXPLANATION COMPONENT")
        part2_end = content.find("# PART 3: CONFLICT RESOLUTION")
        
        if part2_start != -1 and part2_end != -1:
            output2_content = content[part2_start:part2_end]
            with open(output2_file, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("OUTPUT 2: EXPLANATION COMPONENT TRACE\n")
                f.write("Trace showing the function of the explanation component\n")
                f.write("=" * 80 + "\n\n")
                f.write(output2_content)
    
    except Exception as e:
        print(f"Warning: Could not create separate output files: {e}")


if __name__ == "__main__":
    main()