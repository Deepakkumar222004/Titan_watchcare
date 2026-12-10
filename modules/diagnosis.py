"""
modules/diagnosis.py
--------------------
"AI-Based" preliminary watch diagnosis - implemented as a RULE-BASED system.

HONEST NOTE: there is no machine learning and no image recognition here.
The customer chooses an issue type from a list. Each issue type is mapped
(using a Python dictionary) to:

    * a possible problem
    * a simple explanation
    * a recommended service (which links to a price in repair_costs)
    * whether the problem is normally covered by warranty

The uploaded photo is only stored so the technician can look at it. It is
NOT analysed by the computer.

The result is only a preliminary diagnosis. A technician must confirm it.
"""

from modules.cost_estimation import calculate_payable_amount, get_service_cost
from modules.warranty import get_warranty_for_watch, get_warranty_status

DIAGNOSIS_DISCLAIMER = ("This is a preliminary, rule-based diagnosis generated from the "
                        "issue you selected. It is not a final result. A technician will "
                        "inspect the watch and confirm the actual problem.")

# The rule table. Key = issue type chosen by the customer.
# "warranty_covered" is True only for manufacturing-type faults.
# Physical damage (glass, strap, water) and battery wear are not covered.
DIAGNOSIS_RULES = {
    "Battery Problem": {
        "possible_problem": "Weak or dead battery",
        "explanation": ("Quartz watch batteries usually last 2 to 3 years. If the second "
                        "hand jumps in 2-4 second steps or the watch has stopped, the "
                        "battery is most likely drained."),
        "recommended_service": "Battery Replacement",
        "warranty_covered": False,
    },
    "Watch Not Working": {
        "possible_problem": "Movement fault or completely drained battery",
        "explanation": ("When a watch stops completely, the cause is either a dead battery "
                        "or a fault in the movement (the internal mechanism). The technician "
                        "will test the battery first and then inspect the movement."),
        "recommended_service": "Movement Repair",
        "warranty_covered": True,
    },
    "Broken Glass": {
        "possible_problem": "Cracked or shattered watch glass (crystal)",
        "explanation": ("A cracked glass lets dust and moisture enter the watch, which can "
                        "damage the dial and the movement. The glass should be replaced soon."),
        "recommended_service": "Glass Replacement",
        "warranty_covered": False,
    },
    "Strap Damage": {
        "possible_problem": "Torn, worn or broken strap / bracelet",
        "explanation": ("Straps wear out with daily use, sweat and water. A damaged strap or "
                        "a broken buckle can cause the watch to fall off the wrist."),
        "recommended_service": "Strap Replacement",
        "warranty_covered": False,
    },
    "Time Accuracy Problem": {
        "possible_problem": "Movement needs regulation or servicing",
        "explanation": ("If the watch gains or loses more than a few seconds per day, the "
                        "movement may need cleaning, adjustment or a part replacement. A weak "
                        "battery can also cause this."),
        "recommended_service": "Movement Repair",
        "warranty_covered": True,
    },
    "Water Damage": {
        "possible_problem": "Moisture inside the watch case",
        "explanation": ("Fog or water drops under the glass mean the seals (gaskets) have "
                        "failed. Water causes rust inside the movement, so the watch should "
                        "be opened, dried and resealed quickly."),
        "recommended_service": "Water Damage Service",
        "warranty_covered": False,
    },
    "Other": {
        "possible_problem": "Needs physical inspection",
        "explanation": ("The issue does not match a standard category. A technician will "
                        "inspect the watch and describe the problem."),
        "recommended_service": "General Inspection",
        "warranty_covered": False,
    },
}


def get_rule(issue_type):
    """Return the rule for an issue type (falls back to 'Other')."""
    return DIAGNOSIS_RULES.get(issue_type, DIAGNOSIS_RULES["Other"])


def build_diagnosis(issue_type, warranty_status, service_cost_row):
    """Combine the rule, the warranty status and the price into one result.

    This function does not touch the database, so it is easy to test.

    Parameters
        issue_type        e.g. "Broken Glass"
        warranty_status   "Active", "Expired" or "Not Registered"
        service_cost_row  row from repair_costs (dict) or None
    """
    rule = get_rule(issue_type)
    base_cost = float(service_cost_row["base_cost"]) if service_cost_row else 0.0
    estimated_days = service_cost_row["estimated_days"] if service_cost_row else 3

    # Free repair only if the warranty is active AND this issue type is covered
    warranty_covered = warranty_status == "Active" and rule["warranty_covered"]

    return {
        "issue_type": issue_type,
        "possible_problem": rule["possible_problem"],
        "explanation": rule["explanation"],
        "recommended_service": rule["recommended_service"],
        "estimated_cost": base_cost,
        "estimated_days": estimated_days,
        "warranty_status": warranty_status,
        "warranty_covered": warranty_covered,
        "payable_amount": calculate_payable_amount(base_cost, warranty_covered),
    }


def get_preliminary_diagnosis(issue_type, watch_id):
    """Full diagnosis for a customer's watch (reads price + warranty from SQLite)."""
    rule = get_rule(issue_type)
    cost_row = get_service_cost(rule["recommended_service"])
    warranty = get_warranty_for_watch(watch_id)
    status = get_warranty_status(warranty["warranty_expiry_date"] if warranty else None)
    return build_diagnosis(issue_type, status, cost_row)
