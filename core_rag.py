

# ==========================================
# CORE_RAG.PY
# Main workflow of Support Ticket Agent
# ==========================================

# TypedDict is used to define the structure of state.
# Literal restricts category values to specific options.
from typing import TypedDict, Literal

# Import LangGraph components to build the workflow.
from langgraph.graph import StateGraph, START, END

# Import policy_check function from tools.py.
from tools import policy_check


# ==========================================
# 1. STATE SCHEMA
# ==========================================

# TicketState stores all information about a support ticket.
# total=False means fields are optional and can be updated
# as the workflow progresses.

class TicketState(TypedDict, total=False):

    ticket_id: str
    message: str

    # Ticket can belong to one of these four categories.
    category: Literal["billing", "bug", "access", "other"]

    # Stores documents retrieved from the knowledge base.
    retrieved_docs: list[str]

    # Stores generated response and verification feedback.
    draft_reply: str
    critique: str

    # Tracks the number of drafting attempts.
    attempts: int

    # Stores final result: approved, rejected or escalated.
    status: str

    # Additional ticket information.
    priority: str
    human_required: bool

    # Stores the history of all workflow activities.
    audit_trail: list[str]


# ==========================================
# 2. MOCK KNOWLEDGE BASE
# ==========================================

# This dictionary acts as our sample knowledge base.
# Each category contains related support information.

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
# 3. CLASSIFY TICKET NODE
# ==========================================

# This function identifies the type and priority
# of the customer's support ticket.

def classify_ticket(state: TicketState):

    # Read the customer message and convert it to lowercase.
    message = state["message"].lower()

    # Check for high-risk or security-related keywords.
    if any(word in message for word in [
        "fraud",
        "security breach",
        "legal threat",
        "chargeback",
        "unauthorized access"
    ]):

        category = "access"
        priority = "high"
        human_required = True

    # Check for billing-related keywords.
    elif any(word in message for word in [
        "payment",
        "refund",
        "billing",
        "charged",
        "invoice",
        "money"
    ]):

        category = "billing"
        priority = "medium"
        human_required = False

    # Check for technical issues.
    elif any(word in message for word in [
        "error",
        "crash",
        "bug",
        "not working",
        "issue",
        "technical"
    ]):

        category = "bug"
        priority = "medium"
        human_required = False

    # Check for login or account access issues.
    elif any(word in message for word in [
        "password",
        "login",
        "account",
        "access"
    ]):

        category = "access"
        priority = "medium"
        human_required = False

    # If no keyword matches, classify as other.
    else:

        category = "other"
        priority = "low"
        human_required = False

    # Get the previous audit history.
    audit = state.get("audit_trail", [])

    # Return the classification results and update audit history.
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
# 4. RETRIEVE CONTEXT NODE
# ==========================================

# This function retrieves relevant information
# from the knowledge base based on ticket category.

def retrieve_context(state: TicketState):

    # Get the category identified by classify_ticket.
    category = state["category"]

    # Retrieve the first two documents from that category.
    documents = KNOWLEDGE_BASE[category][:2]

    # Get the existing audit history.
    audit = state.get("audit_trail", [])

    # Return retrieved documents and update audit history.
    return {

        "retrieved_docs": documents,

        "audit_trail": audit + [
            f"Retrieved {len(documents)} documents "
            f"from the {category} knowledge base."
        ]
    }


# ==========================================
# 5. DRAFT REPLY NODE
# ==========================================

# This function generates a response for the customer
# using the retrieved documents and policy information.

def draft_reply(state: TicketState):

    # Increase the attempt counter every time a reply is generated.
    attempts = state.get("attempts", 0) + 1

    # Get the customer's ticket ID.
    ticket_id = state["ticket_id"]

    # Get the retrieved knowledge base documents.
    documents = state["retrieved_docs"]

    # Call policy_check function from tools.py.
    # It provides policy information based on ticket category.
    policy = policy_check(state["category"])

    # Get the previous verification feedback, if available.
    previous_critique = state.get("critique", "")

    # Generate a customer-friendly response.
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

    # Retry demonstration:
    # During the first attempt, intentionally omit the ticket ID
    # if the customer message contains "retry-demo".
    # This helps demonstrate the verification and retry process.

    if not (
        "retry-demo" in state["message"].lower()
        and attempts == 1
    ):

        # Add the ticket ID to the generated response.
        reply += f"\n\nTicket ID: {ticket_id}"

    # Get previous audit history.
    audit = state.get("audit_trail", [])

    # If previous feedback exists, record it in the audit trail.
    if previous_critique:

        audit = audit + [
            f"Previous critique considered: {previous_critique}"
        ]

    # Return the generated reply, attempt count and audit history.
    return {

        "draft_reply": reply,

        "attempts": attempts,

        "audit_trail": audit + [
            f"Draft generated. Attempt {attempts}."
        ]
    }


# ==========================================
# 6. VERIFY REPLY NODE
# ==========================================

# This function checks whether the generated response
# satisfies the required quality and safety conditions.

def verify_reply(state: TicketState):

    # Get the generated response.
    reply = state["draft_reply"]

    # Convert the response to lowercase for easy checking.
    lower_reply = reply.lower()

    # CHECK 1: Verify whether the ticket ID is present.
    ticket_check = state["ticket_id"] in reply

    # CHECK 2: Verify whether the response contains
    # information from at least one retrieved document.
    grounded_check = any(
        doc in reply
        for doc in state["retrieved_docs"]
    )

    # CHECK 3: Check whether the response contains rude words.
    rude_words = [
        "stupid",
        "idiot",
        "useless"
    ]

    tone_check = not any(
        word in lower_reply
        for word in rude_words
    )

    # CHECK 4: Prevent unauthorized refund promises.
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

    # CHECK 5: Check whether human review is required.
    # If human_required is True, this check will fail.
    risk_check = not state.get(
        "human_required",
        False
    )

    # Store all verification results in one dictionary.
    checks = {

        "Ticket ID": ticket_check,
        "Groundedness": grounded_check,
        "Tone": tone_check,
        "Policy": policy_check_result,
        "Risk review": risk_check
    }

    # Collect the names of checks that failed.
    failed_checks = [

        name
        for name, passed in checks.items()
        if not passed

    ]

    # If all checks pass, approve the response.
    if not failed_checks:

        status = "approved"

        critique = "All verification checks passed."

    # If any check fails, reject the response.
    else:

        status = "rejected"

        critique = (
            "Verification failed: "
            + ", ".join(failed_checks)
        )

    # Get existing audit history.
    audit = state.get("audit_trail", [])

    # Return verification status and feedback.
    return {

        "status": status,

        "critique": critique,

        "audit_trail": audit + [

            f"Verification attempt {state['attempts']}: "
            f"{status}. {critique}"

        ]
    }


# ==========================================
# 7. CONDITIONAL ROUTING
# ==========================================

# This function decides the next step after verification.
# It chooses approval, retry or human escalation.

def route_after_verify(state: TicketState):

    # If verification succeeds, finish the workflow.
    if state["status"] == "approved":

        return "approved"

    # If verification fails and attempts are below 2,
    # send the workflow back to draft_reply.
    if state["attempts"] < 2:

        return "retry"

    # If maximum attempts are reached, escalate to human support.
    return "escalate"


# ==========================================
# 8. HUMAN ESCALATION NODE
# ==========================================

# This function handles unresolved or high-risk tickets.
# It forwards the request to human support.

def escalate_human(state: TicketState):

    # Get existing audit history.
    audit = state.get("audit_trail", [])

    # Return escalation status and customer message.
    return {

        "status": "escalated",

        "draft_reply": (

            "Your request has been forwarded to our "
            "human support team for further review. "

            f"Ticket ID: {state['ticket_id']}"

        ),

        # Record the escalation in the audit history.
        "audit_trail": audit + [

            "Maximum attempts reached or high-risk issue. "
            "Ticket escalated to human support."

        ]
    }


# ==========================================
# 9. BUILD LANGGRAPH WORKFLOW
# ==========================================

# Create a StateGraph using our TicketState schema.
builder = StateGraph(TicketState)


# ------------------------------------------
# ADD NODES
# ------------------------------------------

# Register each Python function as a LangGraph node.

builder.add_node(
    "classify_ticket",
    classify_ticket
)

builder.add_node(
    "retrieve_context",
    retrieve_context
)

builder.add_node(
    "draft_reply",
    draft_reply
)

builder.add_node(
    "verify_reply",
    verify_reply
)

builder.add_node(
    "escalate_human",
    escalate_human
)


# ------------------------------------------
# CONNECT NODES
# ------------------------------------------

# Workflow starts with ticket classification.
builder.add_edge(
    START,
    "classify_ticket"
)

# After classification, retrieve relevant information.
builder.add_edge(
    "classify_ticket",
    "retrieve_context"
)

# After retrieval, generate the customer response.
builder.add_edge(
    "retrieve_context",
    "draft_reply"
)

# After drafting, verify the response.
builder.add_edge(
    "draft_reply",
    "verify_reply"
)


# ------------------------------------------
# CONDITIONAL ROUTING
# ------------------------------------------

# Decide the next node based on verification results.

builder.add_conditional_edges(

    "verify_reply",

    route_after_verify,

    {
        # If approved, finish the workflow.
        "approved": END,

        # If rejected but retry is available, draft again.
        "retry": "draft_reply",

        # If retry limit is reached, escalate.
        "escalate": "escalate_human"
    }
)


# ------------------------------------------
# CONNECT ESCALATION TO END
# ------------------------------------------

# After human escalation, finish the workflow.
builder.add_edge(
    "escalate_human",
    END
)


# ==========================================
# 10. COMPILE WORKFLOW
# ==========================================

# Compile the graph to create an executable application.
app = builder.compile()
