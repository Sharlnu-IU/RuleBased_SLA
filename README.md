# Student Loan Approval System - Homework 2
## Rule-Based Expert System with Forward Chaining

### Project Overview

This project implements a production system (rule-based expert system) for evaluating US private student loan applications. It uses forward chaining with exhaustive depth-first search to apply rules and derive decisions about loan approvals.

### Key Features

1. **Forward Chaining Engine**: Implements exhaustive depth-first search over all possible variable bindings
2. **Test Predicate Support**: Handles numeric comparisons (>, <, >=, <=) for FICO scores and DTI ratios
3. **Conflict Resolution Strategies**: Three strategies implemented:
   - **Rule Order**: Apply rules in the order they appear (baseline)
   - **Recency**: Prefer rules using recently added facts
   - **Specificity**: Prefer rules with more antecedents (more specific)
4. **Provenance Tracking**: Tracks which rules fired to derive each fact
5. **Explanation Component**: Can explain how any conclusion was reached by tracing back through the rule chain

### Files Included

#### Core Implementation:
- `enhanced_logic_solver.py` - Extended forward chaining engine with conflict resolution and explanation
- `logic_parser.py` - Parser for First-Order Logic knowledge bases
- `student_loans_fixed.kb` - Knowledge base with 17 rules and 3 test scenarios
- `run_student_loans.py` - Main runner script


### Domain: Student Loan Approval

The system evaluates loan applications based on:

**Input Attributes:**
- Enrollment Status (FullTime, HalfTime, NotEnrolled)
- FICO Credit Score (numeric)
- Debt-to-Income Ratio (DTI) (numeric percentage)
- Credit History (Thin, etc.)
- Delinquency Status
- Cosigner Strength

**Derived Attributes:**
- Eligibility (Eligible or not)
- Credit Tier (Strong, Fair, Weak)
- Repayment Capacity (Good, Moderate, Limited)
- Risk Level (Low, High)

**Final Decisions:**
- ApproveStandard
- RequireCosigner
- ApproveWithCosigner
- Decline
- ManualReview

### Test Scenarios

**Scenario A - PersonA (Strong Applicant)**
- Full-time student
- FICO: 740 (strong)
- DTI: 20% (good)
- No delinquencies
- **Expected Decision**: ApproveStandard ✓

**Scenario B - PersonB (Borderline Applicant)**
- Half-time student
- FICO: 660 (fair)
- DTI: 38% (moderate)
- Thin credit history
- Has strong cosigner
- **Expected Decisions**: RequireCosigner, ApproveWithCosigner, ManualReview ✓

**Scenario C - PersonC (High-Risk Applicant)**
- Not currently enrolled (ineligible)
- FICO: 590 (weak)
- DTI: 55% (limited)
- Recent serious delinquency
- **Expected Decision**: Decline ✓

### How to Run

```bash
# Run the complete system
python run_student_loans.py

# The system will:
# 1. Load the knowledge base
# 2. Run forward chaining with rule_order strategy
# 3. Display decisions for all three scenarios
# 4. Demonstrate the explanation component
# 5. Compare all three conflict resolution strategies
# 6. Generate detailed explanation report
```

### Rules Implemented (17 Rules)

**Eligibility Rules:**
1. Half-time enrollment → Eligible
2. Full-time enrollment → Eligible
3. Not enrolled → Decline
4. Loan amount over COA → Decline or Reduce

**Credit Assessment Rules:**
5. FICO >= 720 → Strong credit tier
6. FICO < 640 → Weak credit tier
7. 640 <= FICO < 720 → Fair credit tier

**Repayment Capacity Rules:**
8. DTI < 30% → Good capacity
9. DTI > 45% → Limited capacity
10. 30% <= DTI <= 45% → Moderate capacity

**Risk Assessment Rules:**
11. Recent serious delinquency → High risk
12. No delinquencies → Low risk

**Decision Rules:**
13. Eligible + Strong credit + Good capacity → Approve Standard
14. Thin credit + Eligible → Require Cosigner
15. Eligible + Strong cosigner → Approve With Cosigner
16. High risk + Weak credit → Decline
17. Eligible + Fair credit + Moderate capacity → Manual Review

### Forward Chaining Algorithm

The system implements forward chaining as follows:

```
1. Initialize working memory with initial facts
2. For each cycle:
   a. For each rule:
      - Standardize variables (prevent collisions)
      - Find all substitutions that satisfy antecedents (exhaustive depth-first search)
      - For test predicates (TestGreater, etc.), evaluate numerically
      - For each valid substitution:
        * Apply substitution to consequent
        * Add derived fact to working memory (if new)
        * Track provenance (which rule derived it)
   b. If no new facts added, halt (fixpoint reached)
3. Return all facts and provenance information
```

### Conflict Resolution Strategies

**Rule Order (Baseline)**
- Rules fire in the order they appear in the knowledge base
- Simple and predictable
- No prioritization

**Recency**
- Prioritizes rules whose antecedents match recently added facts
- Each fact has a timestamp (cycle when added)
- Rules using facts from later cycles fire first
- Encourages forward progress

**Specificity**
- Prioritizes rules with more antecedents
- More specific rules (more conditions) fire before general rules
- Helps avoid premature conclusions

**Comparison Results:**
All three strategies produce the same final decisions (completeness property), but may differ in:
- Order of fact derivation
- Readability of trace
- In this domain, all strategies converge in 3 cycles

### Explanation Component

The explanation component can trace back from any derived fact to show:
- Which rule derived it
- What facts the rule matched
- Variable bindings used
- The complete derivation chain

```

### Technical Details

**Unification Algorithm:**
- Implements standard unification from AIMA textbook
- Handles variables, constants, predicates, and lists
- Includes occurs check to prevent circular structures
- Variable standardization ensures unique variable names

**Test Predicate Evaluation:**
- Special handling for numeric comparisons
- TestGreater(var, val), TestLess(var, val)
- TestGreaterEq(var, val), TestLessEq(var, val)
- Evaluated during unification process

**Provenance Tracking:**
- Every derived fact stores:
  - Rule that derived it
  - Antecedent facts that matched
  - Variable substitutions used
  - Cycle in which it was derived

### Challenges Encountered

**From HW1:**
- Prioritizing hard eligibility constraints vs. soft risk heuristics
- Distinguishing thin credit files from weak credit histories
- Defining clear numeric thresholds for DTI and FICO

**From HW2:**
- Converting HW1 rule format to FOL syntax
- Implementing test predicates for numeric comparisons
- Handling variables vs. constants (lowercase vs. uppercase distinction)
- Tracking provenance through complex rule chains
- Designing effective conflict resolution strategies

### Extensions and Improvements

Possible future enhancements:
1. Loop detection in explanation component
2. More sophisticated conflict resolution (e.g., based on rule confidence)
3. Support for uncertainty/confidence scores
4. Interactive explanation interface
5. Rule learning from examples

### References

- Russell & Norvig, "Artificial Intelligence: A Modern Approach" (AIMA)
- Course lecture materials on forward chaining and production systems
- HW1 submission on student loan approval rules
