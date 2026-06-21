# AI Security Papers - Knowledge Base

## Paper 1: Prompt Injection Guardrails in Large Language Models
- **Abstract:** This paper discusses methods for mitigating prompt injection attacks in LLMs. It proposes a dual-agent architecture where a policy evaluator inspects incoming prompts before they reach the main model.
- **Key Findings:** Restricting tool access to specific sub-agents (isolation) reduces the attack surface of prompt injection.

## Paper 2: Data Leakage Prevention in Multi-Agent Systems
- **Abstract:** Multi-agent architectures often suffer from context leakage. This paper outlines techniques for isolating system instructions and conversation histories between sub-agents.
- **Key Findings:** Enforcing strict boundaries on tool context and using isolation scopes prevents cross-agent data leakage.
