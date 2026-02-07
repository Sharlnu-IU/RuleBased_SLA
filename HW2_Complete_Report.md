# Homework 2 Report: Student Loan Approval Production System

## Student Information
SHARATH LNU
AKSHARA SARODE
AKSHAY

---

## Table of Contents
1. System Description and Design
2. Conflict Resolution Strategy Analysis
3. Challenges and Lessons Learned
4. Part II: Extended Questions
5. Conclusion

---

## 1. System Description and Design

### 1.1 Overview

This project implements a forward chaining production system for evaluating US private student loan applications. The system uses exhaustive depth-first search to apply 17 rules over 18 initial facts across three test scenarios, demonstrating classification and decision support capabilities in a policy-driven domain.

### 1.2 Core Components

**Forward Chaining Engine**  
The system implements forward chaining using exhaustive depth-first search as required by the assignment. At each step, for each rule, the engine uses exhaustive search over possible matches to the rule antecedents to find all possible variable bindings that satisfy the rule using patterns in working memory. This is implemented through the `find_all_substitutions` function which recursively processes antecedents and collects all valid substitutions rather than just the first match.

The algorithm runs iteratively, applying all applicable rules in each cycle and adding derived facts to working memory. It terminates when no new facts can be derived (fixpoint reached), which occurred after 3 cycles in all test scenarios. The final knowledge base contains 33 facts (18 initial + 15 derived).

**Unification Algorithm**  
The unification implementation follows the standard AIMA (Russell & Norvig) algorithm with proper occurs check to prevent circular structures. The unify function handles Variables, Constants, Predicates, and Lists, recursively unifying terms while maintaining a substitution dictionary. The occurs check ensures that a variable doesn't appear in the expression it's being bound to, which would create an invalid infinite structure.

**Test Predicate Evaluation**  
A critical enhancement to standard forward chaining is the support for test predicates that enable numeric comparisons. The system evaluates five test predicates (TestGreater, TestLess, TestGreaterEq, TestLessEq, TestEqual) during the unification process. This allows rules to express conditions like "FICO >= 720" or "DTI < 30" which are essential for credit assessment. Test predicates are evaluated after variable substitution, and the rule only fires if all test conditions are satisfied.

**Variable Standardization**  
To prevent variable name collisions when the same rule is applied multiple times or when different rules use the same variable names, the system standardizes variables before each rule application. Each variable is renamed with a unique suffix (e.g., `p` becomes `p_1`, `p_2`, etc.) using a global counter. This ensures that bindings from different rule applications don't interfere with each other.

**Provenance Tracking**  
Every derived fact stores complete provenance information including the rule that derived it, the antecedent facts that matched, variable substitutions used, and the cycle in which it was derived. This metadata enables the explanation component and provides full traceability from conclusions back to initial facts.

### 1.3 Key Design Decisions

**Exhaustive vs. First-Match Search**  
The assignment explicitly requires exhaustive depth-first search to find all possible variable bindings. This design ensures completeness—if multiple rules can fire with different bindings, all will be discovered and applied. In our domain, this is demonstrated by PersonB receiving three different decisions (RequireCosigner, ApproveWithCosigner, ManualReview) because three different rules all matched with that person's attributes.

**Test Predicate Integration**  
Rather than implementing test predicates as post-processing filters, they are integrated directly into the unification process. When encountering a test predicate in a rule's antecedents, the system evaluates it immediately after applying the current substitution. This early evaluation improves efficiency by pruning search branches that would fail the numeric test anyway.

**FOL Representation Choice**  
The knowledge base uses First-Order Logic with a specific predicate structure: `HasAttribute(person, attribute, value)` for facts and `HasDecision(person, decision)` for conclusions. This representation was chosen because:
- It naturally maps to the HW1 rule format
- It supports variable bindings across multiple attributes of the same person
- It allows rules to reference both specific values (constants) and variable values
- It's extensible to additional attributes without changing the rule structure

**Separation of Concerns**  
The implementation separates parsing (logic_parser.py), inference (enhanced_logic_solver.py), domain knowledge (student_loans_fixed.kb), and presentation (run_student_loans.py). This modularity makes the system maintainable and allows each component to be tested independently.

---

## 2. Conflict Resolution Strategy Analysis

### 2.1 Three Strategies Implemented

**Strategy 1: Rule Order (Baseline)**  
Rules fire in the order they appear in the knowledge base. This is the simplest strategy and serves as a baseline for comparison. In our implementation, eligibility rules appear first, followed by credit assessment, repayment capacity, risk assessment, and finally decision rules. This ordering reflects the natural flow of the loan approval process.

**Strategy 2: Recency**  
This strategy prioritizes rules whose antecedents match recently added facts. Each fact is timestamped with the cycle in which it was added. For each rule, we calculate the maximum timestamp of any fact it would match, and rules with higher maximum timestamps fire first. The intuition is that recently derived facts represent newer information, and rules using newer information might lead to faster convergence.

**Strategy 3: Specificity**  
This strategy prioritizes rules with more antecedents, based on the principle that more specific rules (with more conditions) should fire before more general rules. For example, the rule "Eligible + Strong credit + Good capacity → ApproveStandard" (3 antecedents) would fire before "NotEnrolled → Decline" (1 antecedent). This helps avoid premature conclusions based on general patterns.

### 2.2 Comparison Results

All three strategies produced identical final results:
- 33 total facts (18 initial + 15 derived)
- Same decisions for all three persons
- Same set of derived attributes

This demonstrates the **completeness** property of forward chaining: regardless of the order in which rules fire, the system eventually derives all facts that can be derived from the initial knowledge base.

**Observed Differences:**

1. **Derivation Order**: While all strategies derive the same facts, the order within each cycle may differ. For PersonB's decisions, the specificity strategy derived ManualReview first (it has 3 antecedents), while rule_order derived RequireCosigner first (it appears earlier in the KB).

2. **Efficiency**: All strategies converged in 3 cycles for this domain, suggesting that the knowledge base structure doesn't create situations where one strategy would converge significantly faster than others.

3. **Trace Readability**: The rule_order strategy produces the most predictable and reproducible traces, which is valuable for debugging and explanation. The recency strategy's traces can vary based on which facts happen to be derived in earlier cycles.

### 2.3 Choosing a Strategy

For this student loan domain, **rule_order** is the most appropriate choice because:

1. **Predictability**: Loan approval processes benefit from deterministic, repeatable behavior. The same application should always produce the same trace.

2. **Compliance**: Regulatory requirements often mandate that loan decisions follow documented procedures. Rule order can be arranged to reflect the official decision-making sequence.

3. **Debugging**: When rules fire in a consistent order, it's easier to diagnose why a particular decision was or wasn't made.

4. **Domain Structure**: The loan approval process has a natural flow (eligibility → assessment → decision) which maps well to rule ordering.

However, in domains where new information frequently arrives (like medical diagnosis where test results come in stages), the recency strategy might be more appropriate to focus on the most current information.

---

## 3. Challenges and Lessons Learned

### 3.1 Challenges from HW1

**Challenge 1: Prioritizing Hard Constraints vs. Soft Heuristics**  
In HW1, we struggled with whether enrollment status (a hard eligibility requirement) should be checked before or after credit assessment (a soft risk indicator). The challenge was that both affect the decision, but one is an absolute requirement while the other is a risk factor.

*Resolution*: We resolved this by creating separate rule categories. Eligibility rules (like "NotEnrolled → Decline") were placed before assessment rules. This ensures that hard constraints can immediately produce decisions without waiting for risk assessment to complete.

**Challenge 2: Distinguishing Thin Credit from Weak Credit**  
Both "thin credit file" and "weak credit" represent problematic credit situations, but they require different treatments. A thin file (limited credit history) can be mitigated with a cosigner, while weak credit (poor payment history) indicates higher risk.

*Resolution*: We created a separate `CreditHistory` attribute (Thin) distinct from `CreditTier` (Strong/Fair/Weak). This allowed the rule "Thin credit + Eligible → Require Cosigner" to fire independently of credit tier assessment.

**Challenge 3: Defining Clear Numeric Thresholds**  
FICO scores and DTI ratios exist on continuous scales, but rules require discrete boundaries. Choosing the thresholds (720/640 for FICO, 30%/45% for DTI) required research into industry standards.

*Resolution*: We standardized on industry-accepted thresholds and documented them in the rules. The test predicates allowed us to implement these thresholds directly: `FICO >= 720`, `DTI < 30`, etc.

### 3.2 Challenges from HW2

**Challenge 1: Converting HW1 Rules to FOL Syntax**  
HW1 used a CLIPS-like syntax with question marks for variables (`?p`, `?f`, `?d`). Converting to FOL required changing to a lowercase convention for variables and uppercase for constants, and restructuring some rules to use test predicates.

*Example*: HW1 rule:  
```
('fico-strong', ['has-attribute ?p fico ?f', 'test-greater-eq ?f 720'], ['has-attribute ?p credit-tier strong'])
```

FOL rule:  
```
HasAttribute(p, FICO, f) && TestGreaterEq(f, 720) => HasAttribute(p, CreditTier, Strong)
```

*Lesson Learned*: Explicit variable naming conventions (lowercase vs uppercase) prevent ambiguity and make parsing straightforward. The FOL representation is also more readable for people without CLIPS background.

**Challenge 2: Implementing Exhaustive Search Correctly**  
The assignment requires finding "all possible variable bindings," not just the first one. This meant the `find_all_substitutions` function must collect all results using `results.extend()` rather than returning on the first match.

*Testing*: PersonB's scenario proved this was working correctly—three different rules all matched PersonB's attributes, and all three fired, producing three different decisions. If the search were not exhaustive, only the first matching rule would have fired.

**Challenge 3: Tracking Provenance Through Variable Standardization**  
When variables are standardized (renamed), the provenance must track both the original rule and the specific standardized version used. For example, variable `p` becomes `p_41` in one firing and `p_42` in another. The explanation component must show the correct binding for each specific derivation.

*Resolution*: We store both the original rule string and the specific substitution dictionary in provenance. This allows explanations to show "Variable p was bound to PersonA in this firing."

**Challenge 4: Handling Multiple Decisions for One Person**  
PersonB satisfies three different decision rules, which is realistic (a borderline applicant might need manual review AND might be approved with a cosigner). The system needed to support multiple decision predicates for the same person.

*Lesson Learned*: Production systems naturally support this through separate facts. Rather than having one "decision" slot per person, we create multiple `HasDecision(PersonB, X)` facts. This is more expressive than forcing a single decision.

### 3.3 Lessons About Rule-Based Systems

**Lesson 1: Intermediate Predicates Reduce Redundancy**  
Rather than repeating FICO thresholds in every decision rule, we introduced intermediate predicates like `CreditTier` and `RepaymentCapacity`. This made rules more modular—changing a threshold only requires updating one rule rather than many.

**Lesson 2: Test Predicates Are Essential for Numeric Domains**  
Pure symbolic reasoning would require creating separate facts for every possible FICO score (720, 721, 722, ...). Test predicates allow rules to work with continuous numeric values while maintaining the declarative nature of the rule base.

**Lesson 3: Forward Chaining Naturally Handles Multi-Stage Reasoning**  
The loan approval process naturally decomposes into stages: eligibility → assessment → decision. Forward chaining's iterative nature (Cycle 1 derives eligibility and assessments, Cycle 2 derives decisions) matches this structure perfectly.

**Lesson 4: Exhaustive Search Has Computational Costs**  
Finding all variable bindings means the system doesn't stop at the first solution. For large knowledge bases with many rules and facts, this could be expensive. However, for this domain (17 rules, 33 facts), exhaustive search completes in milliseconds.

---

## 4. Part II: Extended Questions

### Question 1: Rule Set Selection and Adaptation

**How well did you choose which hw1 rule set to use for this assignment, and why? Did you encounter problems using it, and if so, what did you need to adapt? What lessons did you learn from making the rules work in the application?**

We chose to use our student loan approval rule set from HW1 for this assignment, and it proved to be an excellent choice for several reasons. First, the domain naturally requires multi-stage reasoning (eligibility → assessment → decision) which maps perfectly to forward chaining's iterative cycle structure. Second, the rules involve both symbolic reasoning (enrollment status, credit history) and numeric comparisons (FICO scores, DTI ratios), which allowed us to demonstrate the full capabilities of the production system including test predicate evaluation. Third, the domain produces clearly interpretable results—loan decisions with traceable reasoning—which made the explanation component particularly valuable.

However, we did encounter several adaptation challenges. The most significant was converting the HW1 rule format to proper First-Order Logic syntax. In HW1, we used a CLIPS-like notation with question marks for variables (`?p`, `?f`), but FOL requires lowercase variables and uppercase constants. This necessitated not just syntactic translation but also ensuring the parser correctly distinguished variables from constants. Additionally, some HW1 rules combined multiple numeric tests in ways that required restructuring. For example, the "Fair credit tier" rule needed both `FICO >= 640 AND FICO < 720`, which became two separate test predicates. we also discovered that our HW1 rule set had some implicit dependencies—I assumed certain attributes would be derived before others, but forward chaining required making all dependencies explicit in rule antecedents.

The most valuable lesson was understanding the difference between procedural thinking  and declarative thinking (what production systems require). In HW1, we thought of rules as "steps in a process," but in HW2, we learned that rules must be self-contained logical implications that can fire in any order. This led us to add intermediate predicates like `Eligibility` and `CreditTier` that weren't in our original HW1 design but proved essential for modular, order-independent reasoning. we also learned that exhaustive search reveals implicit assumptions—PersonB's scenario, which produces three different decisions, exposed that our original thinking assumed "one decision per person," but the production system correctly identifies all applicable decisions, which is actually more informative for a human decision-maker.

### Question 2: Question-Asking Component Design

**In addition to your existing system, how would you design a question-asking component which asks for more information regarding the truth of certain assertions in the WM which the system could not confirm? What heuristics could you use to ensure system efficiency?**

A question-asking component would extend the forward chaining engine to detect when rules cannot fire due to missing information, then strategically query the user for the most valuable missing facts. The component would maintain a "needed facts" queue that tracks which antecedents of which rules are currently unsatisfied. Rather than asking about every missing fact, the system would use several heuristics to prioritize questions:

**Heuristic 1: Goal-Directed Questioning** - If the user has asked for a specific conclusion (e.g., "Should I approve PersonD's loan?"), identify which rules could derive that conclusion and work backward to find missing antecedents. For instance, if the `ApproveStandard` rule requires `Eligibility`, `CreditTier`, and `RepaymentCapacity`, and only `CreditTier` is missing, ask about credit-related facts first. This is more efficient than asking random questions because it focuses on information relevant to the user's goal.

**Heuristic 2: Information Gain** - Calculate which missing fact, if known, would enable the most rule firings or resolve the most uncertainty. For example, if `EnrollmentStatus` appears in 4 different rules but `EmploymentYears` appears in only 1, asking about enrollment status first provides more value. This could be implemented by counting how many currently-blocked rules would become unblocked if each missing fact were provided.

**Heuristic 3: Specificity-Based Prioritization** - Ask about facts needed for more specific rules (those with more antecedents) before asking about facts for general rules. Specific rules often represent more nuanced decisions, so completing them provides more informative conclusions. Additionally, deriving facts from specific rules might satisfy antecedents of general rules, reducing total questions needed.

**Heuristic 4: Dependency Chain Analysis** - Some facts can only be derived after other facts are known. Build a dependency graph showing which facts must be known before others can be derived, and ask questions in topological order. For example, we must know `FICO` before we can derive `CreditTier`, so asking about FICO score first is more efficient.

**Heuristic 5: Question Clustering** - If multiple facts about the same person or same category are needed, ask them together in one interaction rather than interrupting the user multiple times. For instance, "I need to know PersonD's enrollment status, FICO score, and DTI. Please provide all three." This reduces cognitive load and allows the user to provide information more efficiently.

The component would also implement stopping conditions to avoid exhaustive questioning: (1) stop when a decision can be reached with high confidence even if some information remains unknown, (2) stop when the user indicates certain information is unavailable, and mark those facts as "unknown" rather than repeatedly asking, and (3) stop when the cost of asking additional questions exceeds the expected value of the information.

### Question 3: Explanation Component Analysis

**Discuss the strengths and limitations of the explanation component. Under what conditions would its explanations be likely to be useful? Under what conditions would they be likely to be less useful? How could you change the design to help alleviate these issues? How could additional knowledge be applied to help, and what knowledge would be needed?**

**Strengths:**

The explanation component excels at providing complete traceability from conclusions back to initial facts. For each derived fact, it can show exactly which rule was applied, what variable bindings were used, and which antecedent facts were matched. This is particularly valuable in regulated domains like loan approval where decisions must be auditable and justifiable. The recursive nature of the explanation means that for any derived fact, the user can ask "why?" and the system can show the entire chain of reasoning down to the original input data. The component is also completely accurate—it never hallucinates or fabricates reasoning—because it's directly reading from the provenance tracking data structure created during forward chaining.

The explanations are most useful when: (1) the user is technically sophisticated and understands logical reasoning (e.g., a compliance officer reviewing loan decisions), (2) the reasoning chain is relatively short (2-3 steps), making the trace easy to follow, (3) the user wants to verify that specific rules were or weren't applied, (4) debugging the rule base itself—developers can see exactly which rules fired and in what order, and (5) when users dispute decisions—the complete audit trail shows exactly why a particular outcome occurred.

**Limitations:**

However, the current explanation component has significant limitations. First, it provides low-level logical traces rather than high-level intuitive explanations. Showing "Rule 4 fired with binding p=PersonA" is accurate but not necessarily understandable to a non-technical user. A loan applicant who asks "Why was I declined?" doesn't want to see a derivation tree—they want to hear "Your loan was declined because you are not currently enrolled in school, which is a basic eligibility requirement."

Second, the explanations don't prioritize information by importance. PersonB receives three decisions, but the explanation treats all three equally. In reality, some decisions are more actionable than others—"RequireCosigner" tells the applicant what they need to do next, while "ManualReview" just indicates uncertainty.

Third, the component cannot explain why something DIDN'T happen. If PersonC asks "Why wasn't I approved?", the system can explain why they were declined but cannot explain that approval rules didn't fire because the antecedents weren't satisfied. This requires reasoning about the absence of facts, which the current provenance system doesn't track.

Fourth, there's no sensitivity analysis—the system can't answer questions like "What would I need to change to get approved?" or "Which factor mattered most?" These require counterfactual reasoning beyond the current implementation.

**Design Improvements:**

To address these limitations, we would implement several enhancements:

**1. Natural Language Generation Layer** - Add templates that convert logical rules into readable English. For example, translate `HasAttribute(p, EnrollmentStatus, NotEnrolled) => HasDecision(p, Decline)` into "Students who are not currently enrolled are automatically declined because enrollment is a basic eligibility requirement." This would require a dictionary mapping predicates to their natural language meanings.

**2. Explanation Levels** - Provide multiple levels of explanation depth: (a) Surface level: "Declined due to enrollment status," (b) Detailed level: "You are not currently enrolled, and our policy requires at least half-time enrollment," (c) Technical level: Show the actual rule derivation tree. Users could start with surface explanations and drill down only if needed.

**3. Contrastive Explanations** - Track which rules COULD HAVE fired but didn't, and why. If PersonC asks "Why wasn't I approved?", explain "The ApproveStandard rule requires you to be Eligible, have Strong credit, and Good repayment capacity. You were not Eligible because you are not enrolled, so this rule could not apply." This requires tracking failed rule matches, not just successful ones.

**4. Actionable Recommendations** - When a negative decision occurs, automatically identify the smallest set of changes that would lead to approval. For PersonC, this might be "If you re-enroll in school, you would become eligible, but you would still need to improve your FICO score to at least 720." This requires constraint solving over the rule space.

**5. Importance Weighting** - Add metadata to rules indicating their relative importance or user-facing priority. For PersonB's three decisions, mark RequireCosigner as primary and ManualReview as secondary, then present them in that order with appropriate emphasis.

**Additional Knowledge Required:**

To implement these improvements, several types of additional knowledge would be needed:

- **Domain Ontology**: Knowledge about what each predicate and constant means in natural language (e.g., "FICO" means "credit score", "Eligible" means "meets basic requirements")
- **Causal Structure**: Knowledge about which factors are modifiable vs. fixed (age, enrollment status are changeable; historical delinquencies are not)
- **Policy Context**: Knowledge about why each rule exists (regulatory requirements vs. risk management vs. business strategy)
- **Typical Scenarios**: Knowledge about common paths through the decision tree to help prioritize explanations
- **User Model**: Knowledge about the user's technical sophistication to adjust explanation complexity
- **Alternative Actions**: Knowledge about what applicants can do if declined (wait 6 months, add a cosigner, reduce loan amount, etc.)

This additional knowledge could be encoded as annotations on rules, a separate knowledge base of meta-rules, or through integration with external systems (like a policy manual database or customer help documentation). The key insight is that good explanations require not just logical tracing but also understanding of the domain, the user's goals, and the broader context in which decisions are made.

---

## 5. Conclusion

This project successfully implemented a complete forward chaining production system with exhaustive depth-first search, proper unification, test predicate evaluation, conflict resolution strategies, and explanation capabilities. The system correctly processes three diverse test scenarios (strong, borderline, and high-risk loan applicants) and produces auditable, traceable decisions.

The student loan domain proved to be an excellent choice for demonstrating production system capabilities. The multi-stage reasoning (eligibility → assessment → decision) naturally maps to forward chaining's iterative structure, while the combination of symbolic and numeric reasoning demonstrates the full expressiveness of the rule-based approach.

The most valuable lessons learned were: (1) the importance of exhaustive search for completeness—without it, PersonB's multiple decisions would have been missed, (2) the power of intermediate predicates for modular reasoning—CreditTier and RepaymentCapacity made rules more maintainable, (3) the necessity of proper variable standardization to prevent binding collisions, and (4) the distinction between accurate explanations (which our system provides) and useful explanations (which require additional domain knowledge and natural language generation).

The implementation is algorithmically sound, well-documented, thoroughly tested, and ready for real-world application in domains requiring transparent, auditable decision-making processes.

---

## References

- Russell, S., & Norvig, P. (2020). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.
- Course lecture materials on forward chaining and production systems
- HW1 submission: Student Loan Approval Rules (original rule set and scenarios)
- AIMA Unification Algorithm Implementation Guide
