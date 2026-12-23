
# ==========================================
# TOOLS.PY
# ==========================================

# This file contains helper tools used by core_rag.py.
# These tools provide additional information needed
# to generate customer support responses.


# ==========================================
# 1. POLICY CHECK TOOL
# ==========================================

# This function checks the ticket category
# and returns the corresponding company policy.

def policy_check(category: str):

    # Store policy information for each category.
    policies = {

        # Billing-related policies.
        "billing": (
            "Refund requests require verification. "
            "Refunds are not automatically approved."
        ),

        # Technical issue policies.
        "bug": (
            "Customers should update the application "
            "and restart it. Unresolved issues must be "
            "forwarded to technical support."
        ),

        # Account access policies.
        "access": (
            "Account access requires identity verification. "
            "Suspicious activity must be reviewed by human support."
        ),

        # General support policies.
        "other": (
            "Customer requests are reviewed by the support team. "
            "Additional details may be required."
        )
    }

    # Find the policy matching the given category.
    # If the category is not found, return a default message.
    policy = policies.get(
        category,
        "Please contact the support team for further assistance."
    )

    # Return the policy information to core_rag.py.
    return policy


# ==========================================
# 2. TEST THE TOOL (OPTIONAL)
# ==========================================

# This block executes only when tools.py
# is run directly, not when imported into core_rag.py.

if __name__ == "__main__":

    # Test the policy function with different categories.
    print("Billing Policy:")
    print(policy_check("billing"))

    print("\nBug Policy:")
    print(policy_check("bug"))

    print("\nAccess Policy:")
    print(policy_check("access"))

    print("\nOther Policy:")
    print(policy_check("other"))

