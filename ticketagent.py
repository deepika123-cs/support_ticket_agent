from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END


# ==========================================
# 1. STATE SCHEMA
# ==========================================

class TicketState(TypedDict, total=False):
    ticket_id: str
    message: str
    category: Literal["billing", "bug", "access", "other"]
    retrieved_docs: list[str]
    draft_reply: str
    critique: str
    attempts: int
    status: str

    # Additional workflow information
    priority: str
    human_required: bool
    audit_trail: list[str]


# ==========================================
# 2. MOCK KNOWLEDGE BASE
# ==========================================

KNOWLEDGE_BASE = {
    "billing": [
        "Billing issues are reviewed by the billing support team.",
        "Refund requests require verification and are not automatically approved.",
        "Customers can check payment history in their account."
    ],

    "bug": [
        "Customers should update the application to the latest version.",
        "Restarting the application may resolve temporary issues.",
        "Unresolved technical issues should be forwarded to technical support."
    ],

    "access": [
        "Customers can reset their password using Forgot Password.",
        "Account access issues require identity verification.",
        "Suspicious account activity must be reviewed by human support."
    ],

    "other": [
        "Customer support requests are reviewed by the support team.",
        "Customers should provide relevant details for faster assistance.",
        "Unresolved requests can be forwarded to human support."
    ]
}


# ==========================================
# 3. DETERMINISTIC TOOL
# ==========================================

def policy_check(category: str) -> str:

    policies = {
        "billing": (
            "Refund requests require verification. "
            "Never promise an automatic refund."
        ),

        "bug": (
            "Technical problems must be investigated "
            "before promising a permanent fix."
        ),

        "access": (
            "Account access requires identity verification."
        ),

        "other": (
            "Provide only verified information to customers."
        )
    }

    return policies.get(
        category,
        "Follow the standard support policy."
    )


# ==========================================
# 4. CLASSIFY TICKET NODE
# ==========================================

def classify_ticket(state: TicketState):

    message = state["message"].lower()

    if any(word in message for word in
           ["fraud", "security breach", "legal threat",
            "chargeback", "unauthorized access"]):

        category = "access"
        priority = "high"
        human_required = True

    elif any(word in message for word in
             ["payment", "refund", "billing", "charged",
              "invoice", "money"]):

        category = "billing"
        priority = "medium"
        human_required = False

    elif any(word in message for word in
             ["error", "crash", "bug", "not working",
              "issue", "technical"]):

        category = "bug"
        priority = "medium"
        human_required = False

    elif any(word in message for word in
             ["password", "login", "account", "access"]):

        category = "access"
        priority = "medium"
        human_required = False

    else:
        category = "other"
        priority = "low"
        human_required = False

    audit = state.get("audit_trail", [])

    return {
        "category": category,
        "priority": priority,
        "human_required": human_required,
        "audit_trail": audit + [
            f"Ticket classified as {category}. "
            f"Priority: {priority}."
        ]
    }


# ==========================================
# 5. RETRIEVE CONTEXT NODE
# ==========================================

def retrieve_context(state: TicketState):

    category = state["category"]

    # Retrieve two relevant snippets
    documents = KNOWLEDGE_BASE[category][:2]

    audit = state.get("audit_trail", [])

    return {
        "retrieved_docs": documents,
        "audit_trail": audit + [
            f"Retrieved {len(documents)} documents "
            f"from the {category} knowledge base."
        ]
    }


# ==========================================
# 6. DRAFT REPLY NODE
# ==========================================

def draft_reply(state: TicketState):

    attempts = state.get("attempts", 0) + 1

    ticket_id = state["ticket_id"]
    documents = state["retrieved_docs"]

    # Call deterministic policy tool
    policy = policy_check(state["category"])

    previous_critique = state.get("critique", "")

    # Include retrieved information in the reply
    reply = (
        f"Hello,\n\n"
        f"Thank you for contacting our support team.\n\n"
        f"Regarding your issue: {state['message']}\n\n"
        f"Here is the relevant information: "
        f"{documents[0]}\n\n"
        f"Policy information: {policy}\n\n"
        f"We appreciate your patience while we review "
        f"your request."
    )

    # Demonstrate one retry:
    # First attempt intentionally misses ticket ID.
    if not (
        "retry-demo" in state["message"].lower()
        and attempts == 1
    ):
        reply += f"\n\nTicket ID: {ticket_id}"

    audit = state.get("audit_trail", [])

    if previous_critique:
        audit = audit + [
            f"Previous critique considered: {previous_critique}"
        ]

    return {
        "draft_reply": reply,
        "attempts": attempts,
        "audit_trail": audit + [
            f"Draft generated. Attempt {attempts}."
        ]
    }


# ==========================================
# 7. VERIFY REPLY NODE
# ==========================================

def verify_reply(state: TicketState):

    reply = state["draft_reply"]
    lower_reply = reply.lower()

    # Check 1: Ticket ID
    ticket_check = state["ticket_id"] in reply

    # Check 2: Groundedness
    grounded_check = any(
        doc in reply
        for doc in state["retrieved_docs"]
    )

    # Check 3: Tone
    rude_words = ["stupid", "idiot", "useless"]

    tone_check = not any(
        word in lower_reply
        for word in rude_words
    )

    # Check 4: Refund policy
    forbidden_promises = [
        "guaranteed refund",
        "we will refund",
        "refund has been processed",
        "you will receive a refund"
    ]

    policy_check_result = not any(
        phrase in lower_reply
        for phrase in forbidden_promises
    )

    # Check 5: High-risk tickets need human review
    risk_check = not state.get("human_required", False)

    checks = {
        "Ticket ID": ticket_check,
        "Groundedness": grounded_check,
        "Tone": tone_check,
        "Policy": policy_check_result,
        "Risk review": risk_check
    }

    failed_checks = [
        name for name, passed in checks.items()
        if not passed
    ]

    if not failed_checks:
        status = "approved"
        critique = "All verification checks passed."

    else:
        status = "rejected"
        critique = (
            "Verification failed: "
            + ", ".join(failed_checks)
        )

    audit = state.get("audit_trail", [])

    return {
        "status": status,
        "critique": critique,
        "audit_trail": audit + [
            f"Verification attempt {state['attempts']}: "
            f"{status}. {critique}"
        ]
    }


# ==========================================
# 8. CONDITIONAL ROUTING
# ==========================================

def route_after_verify(state: TicketState):

    if state["status"] == "approved":
        return "approved"

    if state["attempts"] < 2:
        return "retry"

    return "escalate"


# ==========================================
# 9. HUMAN ESCALATION NODE
# ==========================================

def escalate_human(state: TicketState):

    audit = state.get("audit_trail", [])

    return {
        "status": "escalated",
        "draft_reply": (
            "Your request has been forwarded to our "
            "human support team for further review. "
            f"Ticket ID: {state['ticket_id']}"
        ),
        "audit_trail": audit + [
            "Maximum attempts reached or high-risk issue. "
            "Ticket escalated to human support."
        ]
    }


# ==========================================
# 10. BUILD LANGGRAPH WORKFLOW
# ==========================================

builder = StateGraph(TicketState)

builder.add_node("classify_ticket", classify_ticket)
builder.add_node("retrieve_context", retrieve_context)
builder.add_node("draft_reply", draft_reply)
builder.add_node("verify_reply", verify_reply)
builder.add_node("escalate_human", escalate_human)

builder.add_edge(START, "classify_ticket")

builder.add_edge(
    "classify_ticket",
    "retrieve_context"
)

builder.add_edge(
    "retrieve_context",
    "draft_reply"
)

builder.add_edge(
    "draft_reply",
    "verify_reply"
)

builder.add_conditional_edges(
    "verify_reply",
    route_after_verify,
    {
        "approved": END,
        "retry": "draft_reply",
        "escalate": "escalate_human"
    }
)

builder.add_edge("escalate_human", END)

app = builder.compile()


# ==========================================
# 11. RUN TEST CASES
# ==========================================

def run_ticket(ticket_id, message):

    initial_state: TicketState = {
        "ticket_id": ticket_id,
        "message": message,
        "category": "other",
        "retrieved_docs": [],
        "draft_reply": "",
        "critique": "",
        "attempts": 0,
        "status": "pending",
        "priority": "low",
        "human_required": False,
        "audit_trail": []
    }

    result = app.invoke(initial_state)

    print("\n" + "=" * 55)
    print("TICKET ID:", result["ticket_id"])
    print("CATEGORY:", result["category"])
    print("PRIORITY:", result["priority"])
    print("ATTEMPTS:", result["attempts"])
    print("FINAL STATUS:", result["status"])

    print("\nFINAL REPLY:")
    print(result["draft_reply"])

    print("\nAUDIT TRAIL:")

    for entry in result["audit_trail"]:
        print("-", entry)



if __name__ == "__main__":

    print("\n===================================")
    print("   CUSTOMER SUPPORT TICKET AGENT")
    print("===================================")

    while True:

        ticket_id = input("\nEnter Ticket ID: ")

        if ticket_id.lower() == "exit":
            print("Thank you! Agent stopped.")
            break

        message = input("Enter Customer Message: ")

        if not message.strip():
            print("Please enter a valid message.")
            continue

        print("\nProcessing your ticket...\n")

        run_ticket(ticket_id, message)