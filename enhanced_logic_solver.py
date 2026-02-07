from typing import List, Dict, Union, Tuple, Generator, Optional, Set
from logic_parser import Predicate, Rule, Term, Variable, Constant
from datetime import datetime

# A substitution is a dictionary mapping variable names (str) to terms (Term)
Substitution = Dict[str, Term]

# Counter for standardizing variables
_var_counter = 0

# Provenance tracking: maps derived facts to the rule and facts that derived them
Provenance = Dict[str, Dict[str, any]]
_provenance: Provenance = {}


def standardize_variables(rule: Rule) -> Rule:
    """
    Standardizes the variables in a rule to ensure they are unique.
    """
    global _var_counter
    _var_counter += 1
    substitution: Substitution = {}

    def collect_variables(predicate: Predicate) -> set:
        """Helper to collect all variable names from a predicate."""
        variables = set()
        for term in predicate.terms:
            if isinstance(term, Variable):
                variables.add(term.value)
        return variables

    def substitute_in_predicate(predicate: Predicate, sub: Substitution) -> Predicate:
        """Apply substitution to a predicate, creating a new one."""
        new_terms = []
        for term in predicate.terms:
            if isinstance(term, Variable) and term.value in sub:
                new_terms.append(sub[term.value])
            else:
                new_terms.append(term)
        return Predicate(predicate.name, new_terms)

    # Collect all variables from the rule
    all_vars = set()
    for antecedent in rule.antecedents:
        all_vars.update(collect_variables(antecedent))
    all_vars.update(collect_variables(rule.consequent))

    # Create substitution mapping
    for var_name in all_vars:
        new_var_name = f"{var_name}_{_var_counter}"
        substitution[var_name] = Variable(new_var_name)

    # Apply substitution
    new_antecedents = [
        substitute_in_predicate(ant, substitution) for ant in rule.antecedents
    ]
    new_consequent = substitute_in_predicate(rule.consequent, substitution)

    return Rule(new_antecedents, new_consequent)


def unify(
    x: Union[Term, Predicate, List],
    y: Union[Term, Predicate, List],
    theta: Substitution,
) -> Optional[Substitution]:
    """
    Implements the UNIFY algorithm from AIMA.
    """
    if theta is None:
        return None

    if x == y:
        return theta

    if isinstance(x, Variable):
        return unify_var(x, y, theta)

    if isinstance(y, Variable):
        return unify_var(y, x, theta)

    if isinstance(x, Predicate) and isinstance(y, Predicate):
        if x.name != y.name:
            return None
        if len(x.terms) != len(y.terms):
            return None
        return unify(x.terms, y.terms, theta)

    if isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y):
            return None
        if len(x) == 0:
            return theta
        return unify(x[1:], y[1:], unify(x[0], y[0], theta))

    return None


def unify_var(
    var: Variable, x: Union[Term, Predicate, List], theta: Substitution
) -> Optional[Substitution]:
    """
    Helper function for UNIFY: unifies a variable with an expression.
    """
    if var.value in theta:
        return unify(theta[var.value], x, theta)

    if isinstance(x, Variable) and x.value in theta:
        return unify(var, theta[x.value], theta)

    if occurs_check(var, x, theta):
        return None

    new_theta = {**theta, var.value: x}
    return new_theta


def occurs_check(
    var: Variable, x: Union[Term, Predicate, List], theta: Substitution
) -> bool:
    """
    Checks if a variable occurs anywhere in an expression.
    """
    if isinstance(x, Variable):
        if x == var:
            return True
        if x.value in theta:
            return occurs_check(var, theta[x.value], theta)
        return False

    if isinstance(x, Predicate):
        return any(occurs_check(var, term, theta) for term in x.terms)

    if isinstance(x, list):
        return any(occurs_check(var, item, theta) for item in x)

    return False


def evaluate_test_predicate(predicate: Predicate, theta: Substitution) -> bool:
    """
    Evaluates test predicates (TestGreater, TestLess, etc.) with numeric comparisons.
    
    Supported predicates:
    - TestGreater(var, value): var > value
    - TestLess(var, value): var < value
    - TestGreaterEq(var, value): var >= value
    - TestLessEq(var, value): var <= value
    - TestEqual(var, value): var == value
    """
    if not predicate.name.startswith("Test"):
        return True  # Not a test predicate, always passes
    
    if len(predicate.terms) != 2:
        raise ValueError(f"Test predicate must have exactly 2 terms: {predicate}")
    
    # Get the variable and value
    var_term = predicate.terms[0]
    value_term = predicate.terms[1]
    
    # Apply substitution to get the actual value
    var_value = _substitute(var_term, theta)
    
    # Convert to numeric values
    try:
        if isinstance(var_value, Variable):
            return False  # Unbound variable, cannot evaluate
        
        # Get numeric value from Constant
        if isinstance(var_value, Constant):
            var_num = float(var_value.value)
        else:
            var_num = float(var_value)
        
        if isinstance(value_term, Constant):
            val_num = float(value_term.value)
        else:
            val_num = float(value_term)
        
        # Perform comparison based on predicate name
        if predicate.name == "TestGreater":
            return var_num > val_num
        elif predicate.name == "TestLess":
            return var_num < val_num
        elif predicate.name == "TestGreaterEq":
            return var_num >= val_num
        elif predicate.name == "TestLessEq":
            return var_num <= val_num
        elif predicate.name == "TestEqual":
            return var_num == val_num
        else:
            raise ValueError(f"Unknown test predicate: {predicate.name}")
    
    except (ValueError, AttributeError) as e:
        print(f"Warning: Could not evaluate test predicate {predicate}: {e}")
        return False


def fol_fc_ask(
    initial_facts: List[Predicate],
    rules: List[Rule],
    strategy: str = "rule_order",
    verbose: bool = True
) -> Tuple[List[Predicate], Provenance]:
    """
    Forward chaining with conflict resolution strategies and provenance tracking.
    
    Args:
        initial_facts: Initial facts in the knowledge base
        rules: List of rules to apply
        strategy: Conflict resolution strategy - one of:
            - "rule_order": Apply rules in the order they appear (default)
            - "recency": Prefer rules that use recently added facts
            - "specificity": Prefer rules with more antecedents
        verbose: If True, print trace output
    
    Returns:
        Tuple of (all_facts, provenance_dict)
    """
    global _provenance
    _provenance = {}
    
    known_facts = list(initial_facts)
    known_facts_set = set(initial_facts)
    
    # Track when facts were added (for recency strategy)
    fact_timestamps = {str(f): 0 for f in initial_facts}
    
    # Mark initial facts in provenance
    for fact in initial_facts:
        _provenance[str(fact)] = {
            "rule": None,
            "antecedents": [],
            "type": "initial_fact"
        }
    
    def find_all_substitutions(
        antecedents: List[Predicate],
        facts_list: List[Predicate],
        theta: Substitution
    ) -> List[Substitution]:
        """
        Recursively find all substitutions that satisfy all antecedents.
        Handles test predicates specially.
        """
        if not antecedents:
            return [theta]
        
        first_ant = antecedents[0]
        rest_ants = antecedents[1:]
        
        # Apply current substitution
        first_ant_substituted = _substitute(first_ant, theta)
        
        results = []
        
        # Special handling for test predicates
        if first_ant_substituted.name.startswith("Test"):
            # Evaluate the test predicate
            if evaluate_test_predicate(first_ant_substituted, theta):
                # Test passed, continue with remaining antecedents
                sub_results = find_all_substitutions(rest_ants, facts_list, theta)
                results.extend(sub_results)
        else:
            # Regular predicate - try to unify with facts
            for fact in facts_list:
                unified_theta = unify(first_ant_substituted, fact, theta)
                if unified_theta is not None:
                    sub_results = find_all_substitutions(rest_ants, facts_list, unified_theta)
                    results.extend(sub_results)
        
        return results
    
    def get_rule_priority(rule: Rule, current_cycle: int) -> float:
        """
        Calculate priority for a rule based on the selected strategy.
        Higher priority = process first.
        """
        if strategy == "rule_order":
            # Rules maintain their original order (handled by not sorting)
            return 0
        
        elif strategy == "recency":
            # Prefer rules whose antecedents use recently added facts
            max_timestamp = 0
            for ant in rule.antecedents:
                if not ant.name.startswith("Test"):
                    # Find matching facts and get their timestamps
                    for fact in known_facts:
                        if unify(ant, fact, {}) is not None:
                            fact_time = fact_timestamps.get(str(fact), 0)
                            max_timestamp = max(max_timestamp, fact_time)
            return max_timestamp
        
        elif strategy == "specificity":
            # Prefer rules with more antecedents (more specific)
            return len(rule.antecedents)
        
        return 0
    
    if verbose:
        print(f"Starting Forward Chaining with {strategy} conflict resolution...")
        print(f"Strategy: {strategy}")
    
    cycle = 1
    
    while True:
        if verbose:
            print(f"\n--- Cycle {cycle} ---")
        
        # Collect all possible rule firings
        rule_firings = []  # List of (rule, substitution, derived_fact)
        
        for rule_idx, rule in enumerate(rules):
            std_rule = standardize_variables(rule)
            substitutions = find_all_substitutions(std_rule.antecedents, known_facts, {})
            
            for theta in substitutions:
                derived_fact = _substitute(std_rule.consequent, theta)
                
                if derived_fact not in known_facts_set:
                    priority = get_rule_priority(rule, cycle)
                    rule_firings.append((rule, rule_idx, theta, derived_fact, priority))
        
        # No new facts can be derived
        if not rule_firings:
            if verbose:
                print("\n--- No new facts added. Halting. ---")
            break
        
        # Apply conflict resolution strategy
        if strategy == "rule_order":
            # Sort by rule index to maintain order
            rule_firings.sort(key=lambda x: x[1])
        elif strategy == "recency":
            # Sort by priority (recency), descending
            rule_firings.sort(key=lambda x: x[4], reverse=True)
        elif strategy == "specificity":
            # Sort by priority (specificity), descending
            rule_firings.sort(key=lambda x: x[4], reverse=True)
        
        # Apply all selected rule firings
        new_derived = []
        for rule, rule_idx, theta, derived_fact, priority in rule_firings:
            if derived_fact not in known_facts_set:
                new_derived.append(derived_fact)
                known_facts_set.add(derived_fact)
                fact_timestamps[str(derived_fact)] = cycle
                
                # Track provenance
                matched_facts = []
                std_rule = standardize_variables(rule)
                for ant in std_rule.antecedents:
                    if not ant.name.startswith("Test"):
                        ant_sub = _substitute(ant, theta)
                        matched_facts.append(str(ant_sub))
                
                _provenance[str(derived_fact)] = {
                    "rule": str(rule),
                    "antecedents": matched_facts,
                    "substitution": {k: str(v) for k, v in theta.items()},
                    "cycle": cycle,
                    "type": "derived"
                }
        
        # Add new facts and print them
        if new_derived:
            for fact in new_derived:
                if verbose:
                    print(f"  Derived: {fact}")
                known_facts.append(fact)
        
        cycle += 1
        
        # Safety check to prevent infinite loops
        if cycle > 100:
            print("\nWarning: Reached maximum cycle limit (100). Halting.")
            break
    
    if verbose:
        print(f"\nForward chaining complete. Final KB size: {len(known_facts)} facts.")
    
    return known_facts, _provenance


def explain_fact(fact_str: str, provenance: Provenance, depth: int = 0) -> None:
    """
    Explains how a fact was derived by recursively showing the rules and antecedents.
    
    Args:
        fact_str: String representation of the fact to explain
        provenance: Provenance dictionary from forward chaining
        depth: Current depth for indentation
    """
    indent = "  " * depth
    
    if fact_str not in provenance:
        print(f"{indent}Fact not found: {fact_str}")
        return
    
    info = provenance[fact_str]
    
    if info["type"] == "initial_fact":
        print(f"{indent}✓ {fact_str} [Initial Fact]")
    else:
        print(f"{indent}✓ {fact_str}")
        print(f"{indent}  → Rule: {info['rule']}")
        if info.get("substitution"):
            print(f"{indent}  → Bindings: {info['substitution']}")
        print(f"{indent}  → Derived in Cycle {info['cycle']} from:")
        
        for ant in info["antecedents"]:
            print(f"{indent}    - {ant}")
            # Recursively explain antecedents
            if ant in provenance:
                explain_fact(ant, provenance, depth + 2)


def generate_explanation_report(provenance: Provenance, target_facts: List[str] = None) -> str:
    """
    Generates a human-readable explanation report.
    
    Args:
        provenance: Provenance dictionary
        target_facts: List of facts to explain (if None, explains all derived facts)
    
    Returns:
        String containing the explanation report
    """
    report = []
    report.append("=" * 80)
    report.append("EXPLANATION REPORT")
    report.append("=" * 80)
    report.append("")
    
    if target_facts is None:
        # Explain all derived facts (not initial facts)
        target_facts = [f for f, info in provenance.items() if info["type"] == "derived"]
    
    for fact_str in target_facts:
        report.append(f"Explaining: {fact_str}")
        report.append("-" * 80)
        
        # Try to find this fact in provenance (flexible matching)
        found_key = None
        
        # First, try exact match
        if fact_str in provenance:
            found_key = fact_str
        else:
            # Try flexible matching - extract key parts
            # For "HasDecision(PersonA, ApproveStandard)", extract PersonA and ApproveStandard
            import re
            match = re.match(r'(\w+)\(([^,]+),\s*([^)]+)\)', fact_str)
            if match:
                pred_name = match.group(1)
                arg1 = match.group(2).strip()
                arg2 = match.group(3).strip()
                
                # Search for a key containing these components
                for key in provenance.keys():
                    if pred_name in key and arg1 in key and arg2 in key:
                        found_key = key
                        break
        
        if found_key:
            # Generate explanation using found key
            explanation_lines = []
            capture_explanation(found_key, provenance, explanation_lines, depth=0)
            report.extend(explanation_lines)
        else:
            report.append(f"Note: Fact was derived but detailed provenance not available.")
            report.append(f"This may be an initial fact or the provenance tracking did not capture it.")
        
        report.append("")
    
    report.append("=" * 80)
    return "\n".join(report)


def capture_explanation(fact_str: str, provenance: Provenance, lines: List[str], depth: int = 0):
    """Helper function to recursively capture explanation into a list of lines."""
    indent = "  " * depth
    
    if fact_str not in provenance:
        lines.append(f"{indent}Fact not in provenance: {fact_str}")
        return
    
    info = provenance[fact_str]
    
    if info["type"] == "initial_fact":
        lines.append(f"{indent}✓ {fact_str} [Initial Fact]")
    else:
        lines.append(f"{indent}✓ {fact_str}")
        lines.append(f"{indent}  → Rule: {info['rule']}")
        if info.get("substitution"):
            lines.append(f"{indent}  → Bindings: {info['substitution']}")
        lines.append(f"{indent}  → Derived in Cycle {info['cycle']} from:")
        
        for ant in info["antecedents"]:
            lines.append(f"{indent}    - {ant}")
            # Recursively explain antecedents
            if ant in provenance:
                capture_explanation(ant, provenance, lines, depth + 2)


def _substitute(
    expr: Union[Term, Predicate, List], theta: Substitution
) -> Union[Term, Predicate, List]:
    """
    Applies a substitution `theta` to an expression `expr`.
    """
    if isinstance(expr, Variable):
        if expr.value in theta:
            return _substitute(theta[expr.value], theta)
        else:
            return expr
    elif isinstance(expr, Predicate):
        new_terms = [_substitute(term, theta) for term in expr.terms]
        return Predicate(expr.name, new_terms)
    elif isinstance(expr, list):
        return [_substitute(item, theta) for item in expr]
    else:
        return expr