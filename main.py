
# ==========================================
# MAIN.PY
# Entry point of Support Ticket Agent
# ==========================================

# Import uuid to generate a unique ticket ID.
import uuid

# Import the compiled LangGraph application
# from core_rag.py.
from core_rag import app


# ==========================================
# 1. GET CUSTOMER INPUT
# ==========================================

# Take the customer's support message.
message = input("Enter customer support message: ")


# ==========================================
# 2. CREATE INITIAL STATE
# ==========================================

# Create the initial state dictionary.
# This contains the information required
# to start the LangGraph workflow.

initial_state = {

    # Generate a unique ticket ID.
    "ticket_id": str(uuid.uuid4())[:8],

    # Store the customer's message.
    "message": message,

    # Initially, no documents are retrieved.
    "retrieved_docs": [],

    # Initially, no reply is generated.
    "draft_reply": "",

    # Initially, no verification feedback exists.
    "critique": "",

    # Number of drafting attempts starts at zero.
    "attempts": 0,

    # Initial status of the ticket.
    "status": "processing",

    # Initially, no audit activities are recorded.
    "audit_trail": []
}


# ==========================================
# 3. RUN LANGGRAPH WORKFLOW
# ==========================================

# Pass the initial state to the compiled graph.
# LangGraph automatically executes the connected nodes.

print("\nProcessing customer ticket...\n")

result = app.invoke(initial_state)


# ==========================================
# 4. DISPLAY TICKET DETAILS
# ==========================================

# Display the generated ticket ID.
print("=" * 50)
print("       SUPPORT TICKET DETAILS")
print("=" * 50)

print("Ticket ID:", result["ticket_id"])

# Display the customer's original message.
print("Customer Message:", result["message"])

# Display the identified ticket category.
print("Category:", result["category"])

# Display the priority of the ticket.
print("Priority:", result["priority"])

# Display whether human review is required.
print("Human Required:", result["human_required"])


# ==========================================
# 5. DISPLAY RETRIEVED DOCUMENTS
# ==========================================

# Show the information retrieved from the knowledge base.

print("\n" + "=" * 50)
print("       RETRIEVED DOCUMENTS")
print("=" * 50)

for index, document in enumerate(
    result["retrieved_docs"],
    start=1
):

    print(f"{index}. {document}")


# ==========================================
# 6. DISPLAY GENERATED REPLY
# ==========================================

# Display the final customer support response.

print("\n" + "=" * 50)
print("       CUSTOMER SUPPORT REPLY")
print("=" * 50)

print(result["draft_reply"])


# ==========================================
# 7. DISPLAY VERIFICATION RESULTS
# ==========================================

# Display the final verification status.
# It can be approved, rejected or escalated.

print("\n" + "=" * 50)
print("       VERIFICATION RESULTS")
print("=" * 50)

print("Status:", result["status"])

# Display the reason for rejection or approval.
print("Critique:", result.get("critique", "No critique available"))

# Display the total number of drafting attempts.
print("Attempts:", result["attempts"])


# ==========================================
# 8. DISPLAY AUDIT TRAIL
# ==========================================

# Audit trail records every important workflow activity.
# It helps us understand what happened during execution.

print("\n" + "=" * 50)
print("       AUDIT TRAIL")
print("=" * 50)

for index, activity in enumerate(
    result.get("audit_trail", []),
    start=1
):

    print(f"{index}. {activity}")


# ==========================================
# 9. WORKFLOW COMPLETED
# ==========================================

print("\n" + "=" * 50)
print("       WORKFLOW COMPLETED")
print("=" * 50)
